from pydantic import BaseModel, validator, constr, validator

class ApplicationCreate(BaseModel):
    notes: constr(max_length=150) = None
    notes: str

    @validator('notes')
    def notes_length(cls, v):
        if len(v) > 150:
            raise ValueError('Notes cannot exceed 150 characters.')
        return v
from pydantic import BaseModel, validator

class ApplicationSchema(BaseModel):
    notes: str

    @validator('notes')
    def notes_length(cls, v):
        if len(v) > 150:
            raise ValueError("Notes cannot exceed 150 characters.")
        return vfrom pydantic import BaseModel, HttpUrl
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