from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.interviewer_service import research_interviewer

router = APIRouter(prefix="/interviewer", tags=["interviewer"])

class InterviewerRequest(BaseModel):
    email: str
    jd_text: str = ""
    company_name: str = ""

@router.post("/research")
def research(payload: InterviewerRequest):
    if "@" not in payload.email:
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid email address"
        )
    try:
        result = research_interviewer(
            interviewer_email=payload.email,
            jd_text=payload.jd_text,
            company_name=payload.company_name
        )
        return result
    except Exception as e:
        logger.error(f"Error in /interviewer/research: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))