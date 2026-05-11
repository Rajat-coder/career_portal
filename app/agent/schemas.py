from typing import List, Optional
from pydantic import BaseModel, Field


class ScrapeJobResult(BaseModel):
    job_title: str = ""
    company_name: str = ""
    jd_text: str = ""
    scrape_failed: bool = False
    message: Optional[str] = None


class ScoreBreakdown(BaseModel):
    skills_alignment: int = Field(ge=0, le=100)
    experience_alignment: int = Field(ge=0, le=100)
    domain_alignment: int = Field(ge=0, le=100)
    overall_reason: str = ""

class ResumeAnalysisResult(BaseModel):
    match_score: int = Field(ge=0, le=100)
    strong_matches: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    summary: str = ""
    evidence: List[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown



class InterviewPrepResult(BaseModel):
    questions: List[str] = Field(default_factory=list)
