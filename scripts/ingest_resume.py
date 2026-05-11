import sys
sys.path.append(".")   # lets Python find the app/ package

from app.services.resume_service import ingest_resume

if __name__ == "__main__":
    # put your resume PDF in the project root and pass the path
    count = ingest_resume("Rajat_Resume_Updated.pdf")
    print(f"Done — {count} chunks stored in pgvector")