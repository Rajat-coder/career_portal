from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

settings.apply_runtime_env()

from app.apis.applications import router as applications_router
from app.apis.analysis import router as analysis_router
from app.apis.agent import router as agent_router
from app.apis.emails import router as emails_router
from app.apis.analytics import router as analytics_router
from app.apis.interviewer import router as interviewer_router
from app.db.session import engine, Base
from app.db.init_vector import enable_pgvector

Base.metadata.create_all(bind=engine)
enable_pgvector()

app = FastAPI(title="Career Intelligence System", version="0.5.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(applications_router)
app.include_router(analysis_router)
app.include_router(agent_router)
app.include_router(emails_router)
app.include_router(analytics_router)
app.include_router(interviewer_router)

@app.get("/health")
def health():
    return {"status": "ok"}
