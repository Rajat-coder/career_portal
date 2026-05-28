@router.post("/applications")
async def create_application(request: Request, application: ApplicationCreate):
    if len(application.notes or '') > 150:
        return JSONResponse(status_code=400, content={"detail": "Notes cannot exceed 150 characters."})
def create_application(application: ApplicationCreate):
    if application.notes and len(application.notes) > 150:
        raise HTTPException(status_code=400, detail="Notes cannot exceed 150 characters.")
    # Further processing of the application
from fastapi import HTTPException

from fastapi import APIRouter, HTTPException, Depends
from app.schemas.applications import Application, Request
from app.models.applications import Application

router = APIRouter()

@router.post("/applications")
def create_application(application: Application):
    try:
        application.validate_notes()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Proceed with saving the applicationfrom fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.applications import Application
from app.schemas.applications import ApplicationCreate
from fastapi.responses import JSONResponse, ApplicationResponse

router = APIRouter(prefix="/applications", tags=["applications"])

@router.middleware("http")
async def validate_notes_length(request: Request, call_next):
    if request.method in ("POST", "PUT"):
        body = await request.json()
        notes = body.get("notes", "")
        if len(notes) > 150:
            raise HTTPException(status_code=400, detail="Notes cannot exceed 150 characters.")
    response = await call_next(request)
    return response

@router.post("/", response_model=ApplicationResponse, status_code=201)
def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)):
    # Depends(get_db) calls get_db(), gets a session, injects it here
    app = Application(**payload.model_dump())
    db.add(app)
    db.commit()
    db.refresh(app)   # refreshes the object with DB-generated values (id, applied_date)
    return app

@router.get("/", response_model=list[ApplicationResponse])
def list_applications(db: Session = Depends(get_db)):
    return db.query(Application).order_by(Application.applied_date.desc()).all()

@router.get("/{app_id}", response_model=ApplicationResponse)
def get_application(app_id: str, db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    return app


from pydantic import BaseModel

class StatusUpdate(BaseModel):
    status: str

@router.patch("/{app_id}/status", response_model=ApplicationResponse)
def update_status(app_id: str, payload: StatusUpdate, db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Not found")
    app.status = payload.status
    db.commit()
    db.refresh(app)
    return app