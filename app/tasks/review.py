"""
Ruminate-Engine Celery Task: Spaced Repetition (Phase 3)

Daily cron task to:
1. Query cards due for review today
2. Log summary statistics
3. (Future) Send notification to user
"""

import logging
from datetime import date

from sqlalchemy import select, func, and_, desc

from app.core.celery_app import celery_app
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_sync_db():
    """Create a synchronous database session for Celery worker."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session, sessionmaker

    engine = create_engine(settings.DATABASE_SYNC_URL, pool_size=5)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


@celery_app.task(name="app.tasks.review.schedule_daily_reviews")
def schedule_daily_reviews() -> dict:
    """
    Daily cron task: compute review statistics and prepare daily review queue.

    This task runs every day (configured in celery_app beat_schedule).
    It queries the database for cards due today and logs a summary.

    Future enhancements:
    - Push notification to user (email/webhook/mobile push)
    - Pre-compute review queue for faster API response
    - Generate daily review report
    """
    logger.info("Running daily review scheduler...")

    db = _get_sync_db()
    try:
        today = date.today()

        # Import models here to avoid circular imports in worker context
        from app.models.models import Card, ReviewLog

        # Count total cards
        total_cards = db.query(func.count(Card.id)).scalar() or 0

        # Count cards with at least one review
        reviewed_cards = db.query(
            func.count(func.distinct(ReviewLog.card_id))
        ).scalar() or 0

        # Count cards due today
        # Get the latest review log per card, then count those due
        latest_subq = (
            db.query(
                ReviewLog.card_id,
                func.max(ReviewLog.review_date).label("max_date"),
            )
            .group_by(ReviewLog.card_id)
            .subquery()
        )

        due_count = (
            db.query(func.count(func.distinct(ReviewLog.card_id)))
            .join(
                latest_subq,
                and_(
                    ReviewLog.card_id == latest_subq.c.card_id,
                    ReviewLog.review_date == latest_subq.c.max_date,
                ),
            )
            .filter(ReviewLog.next_review_date <= today)
            .scalar()
        ) or 0

        # Count overdue cards (due before today)
        overdue_count = (
            db.query(func.count(func.distinct(ReviewLog.card_id)))
            .join(
                latest_subq,
                and_(
                    ReviewLog.card_id == latest_subq.c.card_id,
                    ReviewLog.review_date == latest_subq.c.max_date,
                ),
            )
            .filter(ReviewLog.next_review_date < today)
            .scalar()
        ) or 0

        # Count new cards (never reviewed)
        reviewed_card_ids = db.query(ReviewLog.card_id).distinct().subquery()
        new_cards = (
            db.query(func.count(Card.id))
            .outerjoin(reviewed_card_ids, Card.id == reviewed_card_ids.c.card_id)
            .filter(reviewed_card_ids.c.card_id.is_(None))
            .scalar()
        ) or 0

        summary = {
            "date": today.isoformat(),
            "total_cards": total_cards,
            "reviewed_cards": reviewed_cards,
            "new_cards": new_cards,
            "due_today": due_count,
            "overdue": overdue_count,
        }

        logger.info(
            f"Daily review summary: {summary['due_today']} due, "
            f"{summary['overdue']} overdue, {summary['new_cards']} new cards"
        )

        return summary

    except Exception as exc:
        logger.error(f"Daily review scheduler failed: {exc}", exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()
