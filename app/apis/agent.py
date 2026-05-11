from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.agent.graph import run_agent
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])

class AgentRequest(BaseModel):
    job_url: str
    jd_text: str = ""

class AgentResponse(BaseModel):
    job_title: str | None = None
    company_name: str | None = None
    company_research: str | None = None
    resume_analysis: dict | None = None
    interview_questions: list[str] = Field(default_factory=list)
    cover_letter: str | None = None
    error: str | None = None
    error_message: str | None = None

@router.post("/run", response_model=AgentResponse)
def run_agent_endpoint(payload: AgentRequest):
    if not payload.job_url.startswith("http"):
        raise HTTPException(status_code=400, detail="Provide a valid URL")
    try:
        result = run_agent(payload.job_url, payload.jd_text)
        return result
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Agent execution failed unexpectedly. Check server logs for details."
        )
