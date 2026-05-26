from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.schemas.applications import ApplicationSchema

router = APIRouter(prefix="/applications", tags=["applications"])

class ApplicationRequest(BaseModel):
    company: str
    role: str
    status: str
    applied_date: str
    jd_text: str = None
    source_url: str = None
    resume_version: str = "v1"
    notes: str = None

@router.post("/")
def create_application(application: ApplicationRequest):
    try:
        app_data = ApplicationSchema(**application.dict())
        # Logic to save application to the database goes here
        return {"message": "Application created successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
