from pydantic import BaseModel, validator

class ApplicationSchema(BaseModel):
    notes: str

    @validator('notes')
    def notes_length(cls, v):
        if len(v) > 150:
            raise ValueError('Notes cannot exceed 150 characters.')
        return vfrom pydantic import BaseModel, constr

class ApplicationCreate(BaseModel):
    company: str
    role: str
    notes: constr(max_length=150) = None

class ApplicationUpdate(BaseModel):
    company: str = None
    role: str = None
    notes: constr(max_length=150) = None
