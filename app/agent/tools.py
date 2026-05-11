from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import requests
import json
from bs4 import BeautifulSoup
from app.services.analysis_service import analyse_job
from app.core.config import settings
from app.agent.schemas import ScrapeJobResult, InterviewPrepResult
import logging
logger = logging.getLogger(__name__)



def _parse_json(content: str) -> dict | list:
    """
    Safely parses LLM response as JSON.
    Handles markdown fences like ```json ... ``` which LLM often adds
    even when told not to.
    """
    content = content.strip()

    # Strip markdown fences — this was the main crash cause
    if content.startswith("```"):
        lines = content.split("\n")
        # Remove first line (```json or ```) and last line (```)
        content = "\n".join(lines[1:-1]).strip()

    try:
        return json.loads(content)
    except Exception:
        # Last resort — find the JSON object/array by bracket
        start_obj = content.find("{")
        start_arr = content.find("[")

        if start_obj >= 0 and (start_arr < 0 or start_obj < start_arr):
            end = content.rfind("}") + 1
            return json.loads(content[start_obj:end])
        elif start_arr >= 0:
            end = content.rfind("]") + 1
            return json.loads(content[start_arr:end])

        raise ValueError(f"No JSON found in: {content[:100]}")


@tool
def scrape_job_url(url: str) -> dict:
    """
    Scrapes a job posting URL and extracts the job title,
    company name, and full job description text.
    Use this first when given a job URL.
    """
    from urllib.parse import urlparse, parse_qs

    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    path = parsed_url.path.lower()
    params = parse_qs(parsed_url.query)

    # Known blocked/auth-required domains — skip HTTP call entirely
    BLOCKED = ["linkedin.com", "naukri.com", "indeed.com",
               "glassdoor.com", "facebook.com", "shine.com"]

    if any(d in domain for d in BLOCKED):
        is_linkedin_collection = "linkedin.com" in domain and "collections" in path
        job_id = params.get("currentJobId", [None])[0]

        if is_linkedin_collection and job_id:
            msg = (
                f"This is a LinkedIn feed URL. LinkedIn blocks scraping. "
                f"Job ID is {job_id}. Open linkedin.com/jobs/view/{job_id} "
                f"in your browser, copy the JD text, and paste it in the JD field."
            )
        else:
            msg = (
                f"{domain} blocks automated scraping. "
                f"Please open the job in your browser, copy the full JD, "
                f"and paste it into the JD text field."
            )

        result = ScrapeJobResult(
                    job_title="",
                    company_name="",
                    jd_text="",
                    scrape_failed=True,
                    message=msg
                )
        return result.model_dump()

    # Attempt actual scrape
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    scraped_text = ""
    scrape_error = ""

    try:
        response = requests.get(url, headers=headers, timeout=12)

        if response.status_code == 429:
            scrape_error = "Rate limited (429) — site blocking bots"
        elif response.status_code == 403:
            scrape_error = "Forbidden (403) — site blocking scrapers"
        elif response.status_code not in [200, 201]:
            scrape_error = f"HTTP {response.status_code}"
        else:
            soup = BeautifulSoup(response.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            scraped_text = soup.get_text(separator="\n", strip=True)[:4000]

            if len(scraped_text.strip()) < 300:
                scrape_error = "Page too short — likely JavaScript-rendered"
                scraped_text = ""

    except requests.exceptions.Timeout:
        scrape_error = "Timeout after 12s"
    except Exception as e:
        scrape_error = str(e)

    # If scrape failed — return immediately, do NOT call LLM
    if not scraped_text:
        result = ScrapeJobResult(
            job_title="",
            company_name="",
            jd_text="",
            scrape_failed=True,
            message=f"Could not scrape page: {scrape_error}. Please paste JD text manually."
        )
        return result.model_dump()

    # Only call LLM when we have real text
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0,
                     api_key=settings.OPENAI_API_KEY)

    prompt = ChatPromptTemplate.from_template("""
                Extract from this scraped job page text:
                1. Job title
                2. Company name
                3. Full job description (requirements, responsibilities, skills)

                Only extract what is explicitly in the text. Do NOT guess or invent values.

                Text: {text}

                Extract:
                    - the exact job title
                    - the exact company name
                    - the full job description content relevant to responsibilities, requirements, and skills

                    Only use what is explicitly present in the text.
                    Do not guess or invent values.
                """)

    structured_llm = llm.with_structured_output(ScrapeJobResult)

    chain = prompt | structured_llm
    result = chain.invoke({"text": scraped_text})
    result.scrape_failed = False
    logger.info(
                "scrape_job_url completed",
                extra={
                    "tool_name": "scrape_job_url",
                    "scrape_failed": result.scrape_failed,
                    "job_title": result.job_title[:60],
                    "company_name": result.company_name[:60],
                    "jd_text_len": len(result.jd_text),
                },
            )
    return result.model_dump()


@tool
def search_company_info(company_name: str) -> str:
    """
    Searches for information about a company.
    Returns: what they do, tech stack, size, culture, recent news.
    Use this after scraping the job URL.
    """
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0,
                     api_key=settings.OPENAI_API_KEY)

    prompt = ChatPromptTemplate.from_template("""
            You are a company research assistant.

            Provide a concise briefing about {company_name} covering:
            1. What the company does (product/service)
            2. Their tech stack (if known)
            3. Company size and stage (startup/mid/enterprise)
            4. Culture and engineering practices (if known)
            5. Any recent news or developments

            Be specific and factual. If you don't know something, say so.
            Keep it under 300 words.
            """)
    chain = prompt | llm
    result = chain.invoke({"company_name": company_name})
    logger.info(
            "search_company_info completed",
            extra={
                "tool_name": "search_company_info",
                "company_name": company_name,
                "result_len": len(result.content),
                "preview": result.content[:150],
            },
        )

    return result.content


@tool
def run_resume_analysis(jd_text: str) -> dict:
    """
    Analyses the job description against the candidate's stored resume.
    Returns match score, strong matches, and skill gaps.
    Use this after extracting the JD text.
    """
    result = analyse_job(jd_text)
    logger.info(
            "run_resume_analysis completed",
            extra={
                "tool_name": "run_resume_analysis",
                "jd_text_len": len(jd_text),
                "match_score": result.get("match_score"),
                "strong_matches_count": len(result.get("strong_matches", [])),
                "gaps_count": len(result.get("gaps", [])),
            },
        )

    return result


@tool
def generate_interview_prep(input_data: str) -> list:
    """
    Generates tailored interview questions.
    input_data: JSON string with keys jd_text, company_name,
    company_research, gaps.
    Use this after resume analysis.
    """
    # Parse input — LLM passes a JSON string
    try:
        data = _parse_json(input_data)
    except Exception:
        # If not JSON, treat the whole string as jd_text
        data = {
            "jd_text": input_data,
            "company_name": "",
            "company_research": "",
            "gaps": []
        }

    jd_text = data.get("jd_text", "")
    company_name = data.get("company_name", "")
    company_research = data.get("company_research", "")
    gaps = data.get("gaps", [])

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3,
                     api_key=settings.OPENAI_API_KEY)

    prompt = ChatPromptTemplate.from_template("""
            You are an expert interview coach preparing a backend/AI engineer.

            Company: {company_name}
            Company context: {company_research}
            Job description: {jd_text}
            Candidate skill gaps: {gaps}

            Return 8 specific interview questions this candidate should prepare for.

                Requirements:
                - 2 questions targeting skill gaps
                - 3 technical questions from JD requirements
                - 2 behavioural questions
                - 1 motivation question

                Be specific and role-relevant.
            """)
    

    structured_llm = llm.with_structured_output(InterviewPrepResult)

    chain = prompt | structured_llm
    result = chain.invoke({
        "company_name": company_name,
        "company_research": str(company_research)[:500],
        "jd_text": str(jd_text)[:1000],
        "gaps": str(gaps)
    })
    questions = result.questions
    logger.info(
            "run_resume_analysis completed",
            extra={
                "tool_name": "generate_interview_prep",
                "questions": questions,
            },
        )
    return questions


@tool
def generate_cover_letter(input_data: str) -> str:
    """
    Writes a tailored cover letter for the role.
    input_data: JSON string with keys job_title, company_name,
    company_research, strong_matches, jd_text.
    Use this last, after all research is complete.
    """
    try:
        data = _parse_json(input_data)
    except Exception:
        data = {
            "job_title": "",
            "company_name": "",
            "company_research": "",
            "strong_matches": [],
            "jd_text": input_data
        }

    job_title = data.get("job_title", "")
    company_name = data.get("company_name", "")
    company_research = data.get("company_research", "")
    strong_matches = data.get("strong_matches", [])
    jd_text = data.get("jd_text", "")

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.6,
                     api_key=settings.OPENAI_API_KEY)

    prompt = ChatPromptTemplate.from_template("""
        Write a concise, compelling cover letter for this job application.

        Role: {job_title} at {company_name}
        Company context: {company_research}
        Candidate matching skills: {strong_matches}
        Key JD requirements: {jd_text}

        Guidelines:
        - 3 short paragraphs max
        - First para: specific hook about the company, not generic
        - Second para: 2-3 concrete achievements matching this role
        - Third para: clear ask + why this specific company
        - NO "I am writing to apply for..." openers
        - Sound like a human engineer, not a template
        - Under 250 words
        """)

    chain = prompt | llm
    result = chain.invoke({
        "job_title": job_title,
        "company_name": company_name,
        "company_research": str(company_research)[:500],
        "strong_matches": str(strong_matches),
        "jd_text": str(jd_text)[:800]
    })
    logger.info(
            "run_resume_analysis completed",
            extra={
                "tool_name": "generate_cover_letter",
                "preview lenions": result.content[:150],
            },
        )
    return result.content