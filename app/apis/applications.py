from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from app.models.applications import Application
from app.schemas.applications import ApplicationSchema
from pydantic import ValidationError

router = APIRouter(prefix="/applications", tags=["applications"])

class ApplicationRequest(BaseModel):
    company: str
    role: str
    notes: str = None

@router.post("/")
def create_application(payload: ApplicationRequest):
    try:
        application = Application(
            company=payload.company,
            role=payload.role,
            notes=payload.notes
        )
        # Assume save to database logic here
        return {"message": "Application created successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
