import re
from typing import List

from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

from app.core.config import settings

COLLECTION_NAME = "resume_chunks"

SECTION_PATTERNS = [
    ("summary", r"(?im)^\s*(summary|profile|professional summary)\s*$"),
    ("experience", r"(?im)^\s*(experience|work experience|professional experience|employment)\s*$"),
    ("projects", r"(?im)^\s*(projects|personal projects|selected projects)\s*$"),
    ("skills", r"(?im)^\s*(skills|technical skills|core skills)\s*$"),
    ("education", r"(?im)^\s*(education)\s*$"),
    ("certifications", r"(?im)^\s*(certifications|licenses)\s*$"),
]

def get_vectorstore():
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=settings.OPENAI_API_KEY,
    )
    return PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=settings.DATABASE_URL,
    )

def _extract_resume_text(pdf_path: str) -> str:
    """
    Load all PDF pages and combine them into one resume text blob.
    """
    loader = PyPDFLoader(pdf_path)
    pages = loader.load()
    return "\n\n".join(page.page_content for page in pages if page.page_content.strip())

def _split_into_sections(full_text: str) -> List[tuple[str, str]]:
    """
    Tries to split the resume into semantic sections using common headings.
    If no headings are found, returns one fallback section.
    """
    lines = full_text.splitlines()
    sections: List[tuple[str, List[str]]] = []
    current_section = "general"
    current_lines: List[str] = []

    def detect_section(line: str) -> str | None:
        for section_name, pattern in SECTION_PATTERNS:
            if re.match(pattern, line.strip()):
                return section_name
        return None

    for line in lines:
        detected = detect_section(line)

        if detected:
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = detected
            current_lines = []
            continue

        current_lines.append(line)

    if current_lines:
        sections.append((current_section, current_lines))

    cleaned_sections = []
    for section_name, section_lines in sections:
        text = "\n".join(section_lines).strip()
        if text:
            cleaned_sections.append((section_name, text))

    if not cleaned_sections:
        return [("general", full_text.strip())]

    return cleaned_sections


def _build_resume_chunks(pdf_path: str) -> List[Document]:
    """
    Build semantic resume chunks with metadata.
    Strategy:
    1. Extract full resume text
    2. Split into semantic sections
    3. Split long sections into smaller chunks
    4. Attach metadata to each chunk
    """
    full_text = _extract_resume_text(pdf_path)
    sections = _split_into_sections(full_text)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunk_docs: List[Document] = []

    for section_name, section_text in sections:
        section_doc = Document(
            page_content=section_text,
            metadata={
                "source": "resume",
                "section": section_name,
            },
        )

        split_section_docs = splitter.split_documents([section_doc])

        for idx, doc in enumerate(split_section_docs, start=1):
            doc.metadata["chunk_index"] = idx
            chunk_docs.append(doc)
    return chunk_docs

def ingest_resume(pdf_path: str) -> int:
    """
    Initial ingest of resume chunks into pgvector.
    Use this when setting up the project for the first time.
    """
    chunks = _build_resume_chunks(pdf_path)
    store = get_vectorstore()
    store.add_documents(chunks)
    print(f"Stored {len(chunks)} resume chunks in pgvector")
    return len(chunks)


def reindex_resume(pdf_path: str) -> int:
    """
    Rebuild the entire resume vector collection using the latest chunking logic.
    This should be called whenever chunking/metadata strategy changes.
    """
    store = get_vectorstore()

    # Clear old vector collection
    store.delete_collection()
    store.create_collection()

    # Build new chunks and store again
    chunks = _build_resume_chunks(pdf_path)
    store.add_documents(chunks)

    print(f"Re-indexed resume collection with {len(chunks)} chunks")
    return len(chunks)