from pydantic import BaseModel, validator, HttpUrl
from datetime import datetime
from uuid import UUID
from app.models.applications import ApplicationStatus

class ApplicationCreate(BaseModel):
    company: str
    role: str
    source_url: str | None = None
    jd_text: str | None = None
    notes: str | None = None

class ApplicationResponse(BaseModel):
    id: UUID
    company: str
    role: str
    status: ApplicationStatus
    applied_date: datetime
    resume_version: str

    class Config:
        from_attributes = True   # lets Pydantic read SQLAlchemy objects