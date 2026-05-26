from pydantic import BaseModel, validator, validator

class ApplicationSchema(BaseModel):
    company: str
    role: str
    status: str
    applied_date: str
    jd_text: str = None
    source_url: str = None
    resume_version: str = "v1"
    notes: str = None

    @validator('notes')
    def notes_length(cls, v):
        if v is not None and len(v) > 150:
            raise ValueError('Notes cannot exceed 150 characters.')
        return v
