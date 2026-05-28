import logging
from app.db.session import engine
from sqlalchemy import text

logger = logging.getLogger(__name__)

def enable_pgvector():
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()

    except Exception as e:
        logger.error(f"Failed to enable pgvector: {str(e)}")