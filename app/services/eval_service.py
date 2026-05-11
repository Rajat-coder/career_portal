from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)
from datasets import Dataset
from app.db.session import SessionLocal
from app.models.eval_log import EvalLog
import json


def evaluate_rag_response(
    question: str,
    answer: str,
    contexts: list[str],
    ground_truth: str = ""
) -> dict:
    """
    Runs RAGAS evaluation on a single RAG response.

    Parameters:
    - question: the JD or query that was asked
    - answer: what the LLM returned
    - contexts: the resume chunks that were retrieved (from pgvector)
    - ground_truth: optional — what the ideal answer would be

    RAGAS needs these four things to score the response.
    It internally calls OpenAI to judge quality — so it costs
    a few tokens per evaluation.
    """

    # RAGAS expects a Hugging Face Dataset format
    # Each row is one question-answer-context triplet
    data = {
        "question": [question],
        "answer": [answer],
        "contexts": [contexts],    # list of lists — each question has multiple contexts
        "ground_truth": [ground_truth or answer]
        # if no ground truth provided, use the answer itself
        # this limits recall evaluation but faithfulness still works
    }

    dataset = Dataset.from_dict(data)

    # Run all four metrics
    # This makes several OpenAI calls internally to judge quality
    result = evaluate(
        dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        ]
    )

    scores = {
        "faithfulness": round(float(result["faithfulness"]), 3),
        "answer_relevancy": round(float(result["answer_relevancy"]), 3),
        "context_precision": round(float(result["context_precision"]), 3),
        "context_recall": round(float(result["context_recall"]), 3),
    }

    # Store to DB so we can track quality trends over time
    _save_eval_log(
        eval_type="rag_analysis",
        input_summary=question[:200],
        scores=scores,
        raw_input=question,
        raw_output=answer,
        raw_context=json.dumps(contexts)
    )

    return scores


def _save_eval_log(eval_type, input_summary, scores, raw_input, raw_output, raw_context):
    db = SessionLocal()
    try:
        log = EvalLog(
            eval_type=eval_type,
            input_summary=input_summary,
            faithfulness=scores.get("faithfulness"),
            answer_relevancy=scores.get("answer_relevancy"),
            context_precision=scores.get("context_precision"),
            context_recall=scores.get("context_recall"),
            raw_input=raw_input[:2000],
            raw_output=raw_output[:2000],
            raw_context=raw_context[:3000],
        )
        db.add(log)
        db.commit()
    finally:
        db.close()


def get_eval_trends() -> dict:
    """
    Returns average scores over time — useful for the dashboard.
    Shows whether quality is improving or degrading.
    """
    db = SessionLocal()
    try:
        logs = db.query(EvalLog).order_by(EvalLog.evaluated_at.desc()).limit(50).all()

        if not logs:
            return {}

        return {
            "total_evals": len(logs),
            "avg_faithfulness": round(
                sum(l.faithfulness for l in logs if l.faithfulness) / len(logs), 3
            ),
            "avg_relevancy": round(
                sum(l.answer_relevancy for l in logs if l.answer_relevancy) / len(logs), 3
            ),
            "avg_context_precision": round(
                sum(l.context_precision for l in logs if l.context_precision) / len(logs), 3
            ),
        }
    finally:
        db.close()