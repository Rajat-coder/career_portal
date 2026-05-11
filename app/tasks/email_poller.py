from celery_app import celery
from app.services.gmail_service import fetch_recent_emails
from app.services.classifier_service import classify_email
from app.models.email_log import EmailLog
from app.models.applications import Application, ApplicationStatus
from app.db.session import SessionLocal

@celery.task(name="app.tasks.email_poller.poll_gmail")
def poll_gmail():
    """
    Fetches recent Gmail emails, classifies each one,
    and updates application statuses in the DB.

    This runs every 4 hours via Celery Beat.
    """
    db = SessionLocal()

    try:
        emails = fetch_recent_emails(max_results=50)
        processed = 0
        updated = 0

        for email in emails:
            # Check if we've already processed this exact email
            # gmail_message_id is unique — same email never processed twice
            already_seen = db.query(EmailLog).filter(
                EmailLog.gmail_message_id == email["id"]
            ).first()

            if already_seen:
                continue   # skip — we've handled this one before

            # Classify the email using the LLM
            result = classify_email(email["subject"], email["body"])
            status = result.get("status", "NOISE")
            company = result.get("company")
            confidence = result.get("confidence", 0)

            if status == "NOISE":
                continue

            # Log it regardless of classification
            # This gives us a full audit trail of every email processed
            log = EmailLog(
                gmail_message_id=email["id"],
                subject=email["subject"],
                classification=status,
                company_detected=company,
                confidence=str(confidence),
                raw_snippet=email["snippet"]
            )
            db.add(log)
            processed += 1

            # Only update application status for meaningful classifications
            # NOISE and RECRUITER_PING don't touch our applications
            if status in ["INTERVIEW_INVITE", "REJECTION", "FOLLOW_UP"] and company:
                # Try to find a matching application by company name
                # Case-insensitive match — "razorpay" matches "Razorpay"
                app = db.query(Application).filter(
                    Application.company.ilike(f"%{company}%"),
                    Application.status == ApplicationStatus.APPLIED
                ).first()

                if app:
                    # Map email classification to application status
                    status_map = {
                        "INTERVIEW_INVITE": ApplicationStatus.INTERVIEW,
                        "REJECTION": ApplicationStatus.REJECTED,
                        "FOLLOW_UP": ApplicationStatus.REPLIED,
                    }
                    app.status = status_map[status]
                    updated += 1

        db.commit()
        return {
            "emails_fetched": len(emails),
            "emails_processed": processed,
            "applications_updated": updated
        }

    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()   # always close the session — same pattern as FastAPI's get_db