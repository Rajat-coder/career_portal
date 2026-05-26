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


def score_resume_candidates(
    jd_text: str,
    retrieved_docs_with_scores: list[tuple[Document, float]],
) -> list[dict]:
    """
    Build a scored candidate list from vector-retrieved resume chunks.
    Each candidate keeps both vector similarity info and rerank score.
    """
    scored_candidates = []

    for original_rank, (doc, vector_distance) in enumerate(retrieved_docs_with_scores, start=1):
        rerank_score = _score_chunk_against_jd(jd_text, doc, vector_distance)

        scored_candidates.append({
            "doc": doc,
            "original_rank": original_rank,
            "vector_distance": vector_distance,
            "rerank_score": rerank_score,
            "section": doc.metadata.get("section", "general"),
            "source": doc.metadata.get("source", "resume"),
            "preview": doc.page_content[:200],
        })

    return scored_candidates


def rerank_resume_chunks(
    jd_text: str,
    retrieved_docs_with_scores: list[tuple[Document, float]],
    top_n: int = 4,
) -> tuple[list[Document], list[dict]]:
    """
    Score all candidate chunks, sort them by rerank score,
    and return both selected docs and the full diagnostics list.
    """
    scored_candidates = score_resume_candidates(jd_text, retrieved_docs_with_scores)

    scored_candidates.sort(key=lambda x: x["rerank_score"], reverse=True)

    selected_docs = [item["doc"] for item in scored_candidates[:top_n]]

    for final_rank, item in enumerate(scored_candidates[:top_n], start=1):
        item["selected"] = True
        item["final_rank"] = final_rank

    for item in scored_candidates[top_n:]:
        item["selected"] = False
        item["final_rank"] = None

    return selected_docs, scored_candidates



def analyse_job(jd_text: str) -> dict:

    # STEP 1 — Retrieval: find relevant resume chunks
    store = get_vectorstore()
    candidate_chunks_with_scores = store.similarity_search_with_score(jd_text, k=8)

    relevant_chunks, scored_candidates = rerank_resume_chunks(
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
    retrieval_diagnostics = {
            "candidate_count": len(scored_candidates),
            "selected_count": len(relevant_chunks),
            "candidates": [
                {
                    "original_rank": item["original_rank"],
                    "final_rank": item["final_rank"],
                    "selected": item["selected"],
                    "section": item["section"],
                    "source": item["source"],
                    "preview": item["preview"],
                    "vector_distance": round(float(item["vector_distance"]), 4),
                    "rerank_score": round(float(item["rerank_score"]), 4),
                }
                for item in scored_candidates
            ],
        }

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
    result_dict["retrieval_diagnostics"] = retrieval_diagnostics

    evaluated_answer = f"""
            Match Score: {result.match_score}
            Summary: {result.summary}
            Strong Matches: {", ".join(result.strong_matches)}
            Gaps: {", ".join(result.gaps)}
            Evidence: {" | ".join(result.evidence)}
            Score Breakdown:
            - Skills Alignment: {result.score_breakdown.skills_alignment}
            - Experience Alignment: {result.score_breakdown.experience_alignment}
            - Domain Alignment: {result.score_breakdown.domain_alignment}
            - Overall Reason: {result.score_breakdown.overall_reason}
            """.strip()

    try:
        evaluate_rag_response(
            question=jd_text[:500],
            answer=evaluated_answer,
            contexts=[doc.page_content for doc in relevant_chunks],
        )
    except Exception:
        pass

    return result_dict