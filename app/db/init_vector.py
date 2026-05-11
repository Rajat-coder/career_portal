from app.db.session import engine
from sqlalchemy import text

def enable_pgvector():
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()

    except Exception as e:
        print("❌ Failed to enable pgvector")
        print(f"Error: {e}")