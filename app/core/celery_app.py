"""
Ruminate-Engine Celery Configuration
"""

from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "ruminate_engine",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.tasks.ingestion.process_document": {"queue": "ingestion"},
        "app.tasks.auto_linking.find_card_links": {"queue": "linking"},
    },
    beat_schedule={
        "daily-review-cleanup": {
            "task": "app.tasks.review.schedule_daily_reviews",
            "schedule": 86400,  # Every 24 hours
        },
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])
