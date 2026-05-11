from sqlalchemy import Column, String, DateTime, Float, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
import uuid
from app.db.session import Base

class EvalLog(Base):
    __tablename__ = "eval_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # What was being evaluated
    eval_type = Column(String(50))  # "rag_analysis", "cover_letter", "interview_prep"
    input_summary = Column(Text)    # short description of the input

    # RAGAS scores — all between 0.0 and 1.0
    faithfulness = Column(Float)
    # faithfulness: are the facts in the answer actually in the retrieved context?
    # Low score = hallucination. This is the most important metric for RAG.

    answer_relevancy = Column(Float)
    # answer_relevancy: is the answer actually answering the question asked?
    # Low score = the LLM went off topic.

    context_precision = Column(Float)
    # context_precision: were the retrieved chunks actually useful?
    # Low score = pgvector retrieved irrelevant chunks.

    context_recall = Column(Float)
    # context_recall: did we retrieve enough context to answer fully?
    # Low score = relevant resume chunks were missed.

    evaluated_at = Column(DateTime(timezone=True),
                         default=lambda: datetime.now(timezone.utc))

    raw_input = Column(Text)
    raw_output = Column(Text)
    raw_context = Column(Text)