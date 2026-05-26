from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.schemas.applications import ApplicationSchema

router = APIRouter(prefix="/applications", tags=["applications"])

class ApplicationCreateRequest(BaseModel):
    company: str
    role: str
    status: str
    jd_text: str = None
    source_url: str = None
    resume_version: str
    notes: str = None

@router.post("/create", response_model=ApplicationSchema)
def create_application(application: ApplicationCreateRequest):
    if application.notes and len(application.notes) > 150:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Notes cannot exceed 150 characters."
        )
    # Assume save_application is a function that saves the application to the database
    saved_application = save_application(application)
    return saved_application
