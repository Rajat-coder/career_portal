from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from tavily import TavilyClient

from app.core.config import settings

import json
import re


tavily = TavilyClient(api_key=settings.TAVILY_CLIENT_API_KEY)


def parse_email(email: str) -> dict:
    """
    Extracts name and company from an email address.
    vikas@amara.ai → {name: "Vikas", company: "Amara", domain: "amara.ai"}
    """
    email = email.strip().lower()
    parts = email.split("@")

    if len(parts) != 2:
        return {"name": "", "company": "", "domain": ""}

    name_part = parts[0]
    domain = parts[1]

    # Extract company from domain — amara.ai → Amara
    company = domain.split(".")[0].capitalize()

    # Clean name — vikas.sharma → Vikas Sharma
    name = " ".join(
        part.capitalize()
        for part in re.split(r"[._\-]", name_part)
        if part
    )

    return {
        "name": name,
        "company": company,
        "domain": domain
    }


def research_interviewer(
    interviewer_email: str,
    jd_text: str = "",
    company_name: str = ""
) -> dict:

    # Step 1 — parse the email
    parsed = parse_email(interviewer_email)

    name = parsed["name"]
    company = parsed["company"] or company_name
    domain = parsed["domain"]

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        api_key=settings.OPENAI_API_KEY
    )

    # =========================================================
    # TAVILY SEARCH
    # =========================================================

    search_query = f'"{interviewer_email}" OR "{name}" {company} LinkedIn'

    search_response = tavily.search(
        query=search_query,
        search_depth="basic",
        max_results=3
    )

    results = search_response.get("results", [])

    context = "\n\n".join([
        f"""
        Title: {r.get("title", "")}

        Content:
        {r.get("content", "")[:1000]}
        """
        for r in results
    ])

    # =========================================================
    # RESEARCH PROMPT
    # =========================================================

    research_prompt = ChatPromptTemplate.from_template("""
You are a professional interview researcher.

Research this person using ONLY the provided search results.

Interviewer email:
{email}

Search Results:
{context}

Provide information in this JSON format ONLY:
{{
  "found": true or false,
  "confidence": "high" | "medium" | "low" | "none",
  "role": "their likely job title if known",
  "background": "2-3 sentences about their professional background if known",
  "technical_focus": ["list", "of", "their", "technical", "areas"],
  "interview_style": "what kind of interviewer they likely are",
  "company_context": "1-2 sentences about the company"
}}

Rules:
- Use ONLY information from search results
- Do NOT hallucinate
- If unclear, reduce confidence
""")

    research_chain = research_prompt | llm

    research_resp = research_chain.invoke({
        "email": interviewer_email,
        "context": context
    })

    try:
        llm_research = json.loads(research_resp.content)

    except Exception:
        text = research_resp.content

        start = text.find("{")
        end = text.rfind("}") + 1

        try:
            llm_research = json.loads(text[start:end])

        except Exception:
            llm_research = {
                "found": False,
                "confidence": "none",
                "role": "",
                "background": "",
                "technical_focus": [],
                "interview_style": "",
                "company_context": ""
            }

    # =========================================================
    # QUESTION GENERATION
    # =========================================================

    questions_prompt = ChatPromptTemplate.from_template("""
You are an expert interview coach.

Interviewer details:
- Name: {name}
- Role: {role}
- Company: {company}
- Technical focus areas: {technical_focus}
- Interview style: {interview_style}
- Confidence we know this person: {confidence}

Job description the candidate is interviewing for:
{jd_text}

Generate 10 interview questions this interviewer is LIKELY to ask.

Rules:
- If confidence is "none" or "low": generate questions based on their
  role title and company type only
- If confidence is "medium" or "high": personalise to their known background
- Mix technical depth questions with behavioural ones
- For each question add a brief note on WHY this interviewer would ask it

Return ONLY valid JSON:
{{
  "questions": [
    {{
      "question": "the actual question",
      "why": "why this specific interviewer would ask this",
      "difficulty": "easy" | "medium" | "hard",
      "type": "technical" | "behavioural" | "system-design" | "cultural"
    }}
  ]
}}
""")

    q_chain = questions_prompt | llm

    q_resp = q_chain.invoke({
        "name": name,
        "role": llm_research.get("role", "unknown role"),
        "company": company,
        "technical_focus": str(llm_research.get("technical_focus", [])),
        "interview_style": llm_research.get("interview_style", ""),
        "confidence": llm_research.get("confidence", "none"),
        "jd_text": jd_text[:1500] if jd_text else "Not provided"
    })

    try:
        q_data = json.loads(q_resp.content)
        questions = q_data.get("questions", [])

    except Exception:
        text = q_resp.content

        start = text.find("{")
        end = text.rfind("}") + 1

        try:
            q_data = json.loads(text[start:end])
            questions = q_data.get("questions", [])

        except Exception:
            questions = []

    return {
        "interviewer_email": interviewer_email,
        "interviewer_name": name,
        "company": company,
        "research": llm_research,
        "questions": questions,
        "disclaimer": (
            "Limited public information found. Questions based on role type and company."
            if llm_research.get("confidence") in ["none", "low"]
            else "Questions personalised based on interviewer's known background."
        )
    }