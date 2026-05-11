from langchain_core.prompts import ChatPromptTemplate  
from langchain_openai import ChatOpenAI
from app.services.eval_service import evaluate_rag_response
from app.services.resume_service import get_vectorstore
from app.core.config import settings
from app.agent.schemas import ResumeAnalysisResult
import re
from langchain_core.documents import Document

SECTION_WEIGHTS = {
    "experience": 3.0,
    "projects": 2.5,
    "skills": 2.0,
    "summary": 1.5,
    "general": 1.0,
    "education": 0.8,
    "certifications": 1.0,
}


def _extract_keywords(text: str) -> set[str]:
    """
    Very simple keyword extractor.
    Keeps alphanumeric words with length >= 3.
    """
    words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.-]{2,}\b", text.lower())
    return set(words)


def _score_chunk_against_jd(jd_text: str, doc: Document, vector_distance: float) -> float:
    """
    Heuristic reranking score.
    Higher is better.
    Combines:
    - keyword overlap with JD
    - section importance
    - vector similarity signal
    """
    jd_keywords = _extract_keywords(jd_text)
    chunk_keywords = _extract_keywords(doc.page_content)

    overlap = len(jd_keywords.intersection(chunk_keywords))

    section = doc.metadata.get("section", "general")
    section_weight = SECTION_WEIGHTS.get(section, 1.0)

    # similarity_search_with_score often returns distance-like scores
    # smaller distance is usually better, so invert it
    vector_score = 1 / (1 + max(vector_distance, 0))

    final_score = (
        overlap * 2.0 +
        section_weight * 1.5 +
        vector_score * 5.0
    )

    return final_score


def rerank_resume_chunks(jd_text: str, retrieved_docs_with_scores: list[tuple[Document, float]], top_n: int = 4) -> list[Document]:
    """
    Retrieve candidate chunks first, then rerank them using a simple heuristic.
    """
    scored = []

    for doc, vector_distance in retrieved_docs_with_scores:
        rerank_score = _score_chunk_against_jd(jd_text, doc, vector_distance)
        scored.append((doc, rerank_score))

    scored.sort(key=lambda x: x[1], reverse=True)

    return [doc for doc, _ in scored[:top_n]]



def analyse_job(jd_text: str) -> dict:

    # STEP 1 — Retrieval: find relevant resume chunks
    store = get_vectorstore()
    candidate_chunks_with_scores = store.similarity_search_with_score(jd_text, k=8)
    relevant_chunks = rerank_resume_chunks(
        jd_text=jd_text,
        retrieved_docs_with_scores=candidate_chunks_with_scores,
        top_n=4,
    )
    retrieved_context = [
        {
            "chunk_id": i + 1,
            "preview": doc.page_content[:200],
            "section": doc.metadata.get("section", "unknown"),
            "source": doc.metadata.get("source", "resume"),
        }
        for i, doc in enumerate(relevant_chunks)
    ]
    resume_context = "\n\n".join([
            f"[Resume Chunk {i+1}]\n{doc.page_content}"
            for i, doc in enumerate(relevant_chunks)
        ])

    # STEP 2 — Augmentation: build the prompt
    prompt = ChatPromptTemplate.from_template("""
                    You are an expert technical recruiter and career coach.

                    RELEVANT RESUME SECTIONS:
                    {resume_context}

                    JOB DESCRIPTION:
                    {jd_text}

                    Analyse how well this candidate matches the job.

                    Return:
                    - an overall match score from 0 to 100
                    - strong matches based only on explicit evidence from the resume context
                    - gaps based on missing or weaker areas compared to the JD
                    - a short 2 sentence summary
                    - 2 to 4 short evidence snippets copied or closely paraphrased from the resume context
                    - a score breakdown with:
                    - skills_alignment
                    - experience_alignment
                    - domain_alignment
                    - overall_reason

                    Scoring guidance:
                    - skills_alignment = how well the technical skills match the JD
                    - experience_alignment = how well the candidate's work/project experience matches the JD responsibilities
                    - domain_alignment = how close the candidate is to the domain/problem space of the role
                    - overall_reason = explain what most influenced the final score

                    Rules:
                    - Use only the provided resume context
                    - Do not invent experience that is not present
                    - Evidence must come from the retrieved resume sections
                    - Strong matches must align with both the resume context and the JD
                    - The overall score should be consistent with the sub-scores
            """)

    # STEP 3 — Generation: call the LLM
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.OPENAI_API_KEY
    )
    structured_llm = llm.with_structured_output(ResumeAnalysisResult)

    chain = prompt | structured_llm
    result = chain.invoke({
    "resume_context": resume_context,
    "jd_text": jd_text
        })
    result_dict = result.model_dump()
    result_dict["retrieved_context"] = retrieved_context

    try:
        evaluate_rag_response(
            question=jd_text[:500],
            answer=result.summary,
            contexts=[doc.page_content for doc in relevant_chunks],
        )
    except Exception:
        pass

    return result_dict