from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.email_log import EmailLog

router = APIRouter(prefix="/emails", tags=["emails"])

@router.get("/")
def get_email_logs(db: Session = Depends(get_db)):
    logs = db.query(EmailLog).order_by(
        EmailLog.processed_at.desc()
    ).limit(50).all()

    return [
        {
            "id": str(log.id),
            "subject": log.subject,
            "classification": log.classification,
            "company_detected": log.company_detected,
            "confidence": log.confidence,
            "processed_at": log.processed_at.isoformat() if log.processed_at else None,
            "raw_snippet": log.raw_snippet,
        }
        for log in logs
    ]