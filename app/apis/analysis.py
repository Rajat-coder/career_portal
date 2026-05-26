from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.db.session import get_db
from app.models.applications import Application
from app.services.analysis_service import analyse_job 
from app.agent.schemas import ResumeAnalysisResult

router = APIRouter(prefix="/analyse", tags=["analysis"])

class AnalyseRequest(BaseModel):
    jd_text: str
    application_id: str | None = None  # optional — link to an application

class AnalyseResponse(ResumeAnalysisResult):
    retrieved_context: list[dict] = Field(default_factory=list)
    retrieval_diagnostics: dict = Field(default_factory=dict)

@router.post("/", response_model=AnalyseResponse)
def analyse(payload: AnalyseRequest, db: Session = Depends(get_db)):
    if len(payload.jd_text.strip()) < 100:
        raise HTTPException(
            status_code=400,
            detail="JD text too short. Paste the full job description."
        )

    result = analyse_job(payload.jd_text)

    # If an application_id was passed, save the match score to DB
    # so we can track it over time — useful in Phase 5 analytics
    if payload.application_id:
        app = db.query(Application).filter(
            Application.id == payload.application_id
        ).first()
        if app:
            app.notes = f"Match score: {result['match_score']}% | Gaps: {', '.join(result['gaps'])}"
            db.commit()

    return result