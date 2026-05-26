from pydantic import BaseModel, constr

class ApplicationCreate(BaseModel):
    company: str
    role: str
    notes: constr(max_length=150) = None

class ApplicationUpdate(BaseModel):
    company: str = None
    role: str = None
    notes: constr(max_length=150) = None
