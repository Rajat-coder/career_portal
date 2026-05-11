from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery = Celery(
    "career_intel",
    broker=settings.CELERY_BROKER_URL,     # Redis is the message broker
    backend=settings.CELERY_BROKER_URL,    # Redis also stores task results
    include=["app.tasks.email_poller"]     # tells Celery where to find tasks
)

celery.conf.beat_schedule = {
    "poll-gmail-every-4-hours": {
        "task": "app.tasks.email_poller.poll_gmail",
        "schedule": crontab(minute=0, hour="*/4"),
        # crontab(minute=0, hour="*/4") means:
        # "at minute 0, every 4 hours" — so 00:00, 04:00, 08:00 etc.
        # For testing, change to: schedule=30.0 (every 30 seconds)
    }
}

celery.conf.timezone = "Asia/Kolkata"