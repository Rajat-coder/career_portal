from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
import uuid
from app.db.session import Base

class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    gmail_message_id = Column(String(200), unique=True, nullable=False)
    # unique=True is critical — if we've seen this Gmail message ID before,
    # don't process it again. Prevents duplicate status updates.

    subject = Column(String(500))
    classification = Column(String(50))   # INTERVIEW, REJECTION, NOISE etc
    company_detected = Column(String(200))
    confidence = Column(String(10))
    processed_at = Column(DateTime(timezone=True),
                         default=lambda: datetime.now(timezone.utc))
    raw_snippet = Column(Text)