from sqlalchemy import Column, String, DateTime, Text, Enum
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
import uuid
import enum
from app.db.session import Base

class ApplicationStatus(enum.Enum):
    APPLIED = "applied"
    REPLIED = "replied"
    INTERVIEW = "interview"
    REJECTED = "rejected"
    OFFER = "offer"

class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company = Column(String(200), nullable=False)
    role = Column(String(200), nullable=False)
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.APPLIED)
    applied_date = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    jd_text = Column(Text, nullable=True)       # job description — used in Phase 2
    source_url = Column(String(500), nullable=True)
    resume_version = Column(String(50), default="v1")
    notes = Column(Text, nullable=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.notes and len(self.notes) > 150:
            raise ValueError("Notes cannot exceed 150 characters.")
