import ast
import json

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import ToolNode
from app.agent.state import AgentState
from app.agent.tools import (
    scrape_job_url,
    search_company_info,
    run_resume_analysis,
    generate_interview_prep,
    generate_cover_letter,
)
from app.core.config import settings
import logging
logger = logging.getLogger(__name__)

tools = [
    scrape_job_url,
    search_company_info,
    run_resume_analysis,
    generate_interview_prep,
    generate_cover_letter,
]

# This is the LLM that decides which tool to call next.
# bind_tools() tells the LLM about available tools so it can
# choose the right one based on current state.
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=settings.OPENAI_API_KEY
        ).bind_tools(tools)


def _decode_tool_payload(content):
    """
    ToolMessage.content can arrive as native Python objects, JSON strings,
    or stringified Python literals depending on the tool/runtime path.
    """
    if isinstance(content, (dict, list)):
        return content

    if isinstance(content, str):
        text = content.strip()
        if not text:
            return None

        try:
            return json.loads(text)
        except Exception:
            pass

        try:
            return ast.literal_eval(text)
        except Exception:
            return None

    return None


def _coerce_text(content) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
            else:
                parts.append(str(item))
        return "\n".join(part for part in parts if part).strip()

    return str(content)


def agent_node(state: AgentState) -> AgentState:
    system_prompt = """You are a career intelligence agent.

            Work through these steps IN ORDER:
            1. Call scrape_job_url to get the JD and company name
            2. Call search_company_info with the company name
            3. Call run_resume_analysis with the jd_text
            4. Call generate_interview_prep with data collected
            5. Call generate_cover_letter with data collected

            CRITICAL RULES:
            - Call each tool EXACTLY ONCE — never retry a tool
            - If scrape_job_url returns scrape_failed=true:
                * Do NOT retry scraping
                * Do NOT call any other tools
                * Respond with exactly this format:
                SCRAPE_FAILED: [copy the message field from the tool result here]
                * Stop immediately
            - If jd_text is available, proceed through all 5 steps
            - After all 5 tools are called once, stop
            """
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}


# ToolNode is a LangGraph built-in that:
# 1. Reads the last message to find the tool call
# 2. Calls the actual Python function
# 3. Returns the result as a ToolMessage
# You don't write this — LangGraph handles it
tool_node = ToolNode(tools)


def should_continue(state: AgentState) -> str:
    """
    This is the router — it decides which node to go to next.
    LangGraph calls this after every agent_node execution.

    Returns the name of the next node to run.
    This is how LangGraph implements conditional branching.
    """
    last_message = state["messages"][-1]

    # If the LLM called a tool, go run that tool
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    logger.info(
        "agent finished tool calling phase",
        extra={"route": "end"},
    )

    # If no tool call, the agent decided it's done
    return "end"


def extract_results(state: AgentState) -> AgentState:
    """
    Collects results from all tool messages in the conversation history.
    Handles partial failures gracefully.
    """
    resume_analysis = {}
    interview_questions = []
    cover_letter = ""
    company_research = ""
    jd_text = ""
    job_title = ""
    company_name = ""
    error = ""
    error_message = ""

    for msg in state["messages"]:
        if not hasattr(msg, "name"):
            continue

        content = msg.content
        data = _decode_tool_payload(content)
        text_content = _coerce_text(content)

        if msg.name == "scrape_job_url" and data:
            if data.get("scrape_failed"):
                error = "scrape_failed"
                error_message = data.get("message", "Could not scrape this job page.")
            else:
                if data.get("job_title") and data["job_title"] not in ["...", "Could not extract", ""]:
                    job_title = data["job_title"]
                if data.get("company_name") and data["company_name"] not in ["...", "Could not extract", ""]:
                    company_name = data["company_name"]
                if data.get("jd_text") and data["jd_text"] not in ["...", ""]:
                    jd_text = data["jd_text"]

        elif msg.name == "search_company_info":
            # This returns plain text, not JSON
            company_research = text_content

        elif msg.name == "run_resume_analysis" and data:
            if isinstance(data, dict) and "match_score" in data:
                resume_analysis = data

        elif msg.name == "generate_interview_prep" and data:
            if isinstance(data, list):
                interview_questions = data
            elif isinstance(data, dict):
                interview_questions = data.get("questions", [])
                # handle case where questions is list of dicts
                if interview_questions and isinstance(interview_questions[0], dict):
                    interview_questions = [q.get("question", str(q)) for q in interview_questions]

        elif msg.name == "generate_cover_letter":
            cover_letter = text_content

    # If company_name still empty, try to extract from URL
    if not company_name and state.get("job_url"):
        url = state["job_url"]
        # naukri.com/job-listings-senior-engineer-razorpay → "razorpay"
        parts = url.split("/")[-1].split("-")
        if len(parts) > 3:
            company_name = parts[-4].capitalize() if len(parts) >= 4 else "Unknown"
    
    logger.info(
        "extract_results completed",
        extra={
            "job_title_present": bool(job_title),
            "company_name_present": bool(company_name),
            "company_research_present": bool(company_research),
            "resume_analysis_present": bool(resume_analysis),
            "interview_questions_count": len(interview_questions),
            "cover_letter_present": bool(cover_letter),
            "error": error,
        },
    )

    return {
        "jd_text": jd_text,
        "job_title": job_title or "Role not extracted",
        "company_name": company_name or "Company not extracted",
        "company_research": company_research,
        "resume_analysis": resume_analysis,
        "interview_questions": interview_questions,
        "cover_letter": cover_letter,
        "error": error,
        "error_message": error_message,
    }
