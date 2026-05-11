from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from app.db.session import get_db
from app.models.applications import Application, ApplicationStatus
from app.models.eval_log import EvalLog
from app.services.eval_service import get_eval_trends

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/funnel")
def get_funnel(db: Session = Depends(get_db)):
    """
    Returns your application funnel — how many at each stage.
    This is the core metric: applied → replied → interview → offer.
    """
    total = db.query(Application).count()
    replied = db.query(Application).filter(
        Application.status.in_([
            ApplicationStatus.REPLIED,
            ApplicationStatus.INTERVIEW,
            ApplicationStatus.OFFER
        ])
    ).count()
    interviews = db.query(Application).filter(
        Application.status == ApplicationStatus.INTERVIEW
    ).count()
    offers = db.query(Application).filter(
        Application.status == ApplicationStatus.OFFER
    ).count()
    rejected = db.query(Application).filter(
        Application.status == ApplicationStatus.REJECTED
    ).count()

    return {
        "total_applied": total,
        "total_replied": replied,
        "total_interviews": interviews,
        "total_offers": offers,
        "total_rejected": rejected,
        "reply_rate": round(replied / total * 100, 1) if total else 0,
        "interview_rate": round(interviews / total * 100, 1) if total else 0,
    }


@router.get("/patterns")
def get_patterns(db: Session = Depends(get_db)):
    """
    The intelligence layer — surfaces patterns from your data.
    Which types of companies reply? What roles match you best?
    Becomes more useful the more applications you log.
    """
    # Average match score per company (from notes field)
    # In a later version you'd store this in a proper column
    apps = db.query(Application).all()

    # Extract scores from notes
    import re
    scored = []
    for app in apps:
        if app.notes:
            match = re.search(r"Match score: (\d+)%", app.notes)
            if match:
                scored.append({
                    "company": app.company,
                    "role": app.role,
                    "score": int(match.group(1)),
                    "status": app.status.value
                })

    if not scored:
        return {"message": "No scored applications yet — run JD analysis first"}

    avg_score = round(sum(s["score"] for s in scored) / len(scored), 1)
    high_match = [s for s in scored if s["score"] >= 70]
    low_match = [s for s in scored if s["score"] < 50]

    return {
        "avg_match_score": avg_score,
        "high_match_applications": len(high_match),
        "low_match_applications": len(low_match),
        "top_matches": sorted(scored, key=lambda x: x["score"], reverse=True)[:5],
        "insight": _generate_insight(avg_score, len(high_match), len(scored))
    }


@router.get("/eval-quality")
def get_eval_quality():
    """Returns LLM output quality scores from RAGAS evaluations."""
    return get_eval_trends()


def _generate_insight(avg_score: float, high_matches: int, total: int) -> str:
    """Simple rule-based insight — no LLM needed for this."""
    if avg_score >= 75:
        return "Strong match profile — you're targeting the right roles."
    elif avg_score >= 60:
        return f"{high_matches} of {total} roles are strong matches. Consider focusing applications on those."
    else:
        return "Match scores are low — your resume may need updating, or you're targeting roles with skill gaps."