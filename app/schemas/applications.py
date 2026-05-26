from pydantic import BaseModel, constr

class ApplicationSchema(BaseModel):
    id: str
    company: str
    role: str
    status: str
    applied_date: str
    jd_text: str = None
    source_url: str = None
    resume_version: str
    notes: constr(max_length=150) = None  # Added length constraint

    class Config:
        orm_mode = True
