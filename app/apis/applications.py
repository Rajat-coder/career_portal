from fastapi import APIRouter, HTTPException
from app.models.applications import Application

router = APIRouter()

@router.post("/applications")
def create_application(application_data):
    application = Application(**application_data)
    try:
        application.validate_notes()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Save application logic here
    return {"message": "Application created successfully"}

@router.put("/applications/{application_id}")
def update_application(application_id: str, application_data):
    # Fetch application logic here
    application = Application(**application_data)
    try:
        application.validate_notes()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Update application logic here
    return {"message": "Application updated successfully"}from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.applications import Application
from app.schemas.applications import ApplicationCreate, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["applications"])

@router.post("/create")
def create_application(application: ApplicationCreate, db: Session = Depends(get_db)):
    if len(application.notes) > 150:
        raise HTTPException(status_code=400, detail="Notes cannot exceed 150 characters.")
    new_application = Application(**application.dict())
    db.add(new_application)
    db.commit()
    db.refresh(new_application)
    return new_application

@router.put("/update/{application_id}")
def update_application(application_id: str, application: ApplicationUpdate, db: Session = Depends(get_db)):
    db_application = db.query(Application).filter(Application.id == application_id).first()
    if not db_application:
        raise HTTPException(status_code=404, detail="Application not found")
    if len(application.notes) > 150:
        raise HTTPException(status_code=400, detail="Notes cannot exceed 150 characters.")
    for key, value in application.dict().items():
        setattr(db_application, key, value)
    db.commit()
    db.refresh(db_application)
    return db_application
