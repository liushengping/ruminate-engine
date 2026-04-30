"""
Ruminate-Engine Review Service

Business logic for spaced repetition:
- Submit a review (user rates a card)
- Query cards due for review today
"""

import logging
from datetime import date
from uuid import UUID
from typing import Any

from sqlalchemy import select, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Card, ReviewLog
from app.services.fsrs import fsrs, CardScheduling

logger = logging.getLogger(__name__)


async def submit_review(
    db: AsyncSession,
    card_id: UUID,
    quality_score: int,
) -> ReviewLog:
    """
    Submit a review for a card and compute next review date via FSRS.

    Args:
        db: Async database session
        card_id: The card being reviewed
        quality_score: 1=Again, 2=Hard, 3=Good, 4=Easy

    Returns:
        The created ReviewLog record
    """
    # Verify card exists
    card = await db.get(Card, card_id)
    if not card:
        raise ValueError(f"Card not found: {card_id}")

    # Fetch the last review log for this card (if any)
    last_log_query = (
        select(ReviewLog)
        .where(ReviewLog.card_id == card_id)
        .order_by(desc(ReviewLog.review_date))
        .limit(1)
    )
    result = await db.execute(last_log_query)
    last_log = result.scalar_one_or_none()

    today = date.today()

    # Compute elapsed days since last review
    if last_log and last_log.last_review_date:
        elapsed_days = (today - last_log.last_review_date).days
    else:
        elapsed_days = 0

    # Call FSRS algorithm
    scheduling = fsrs.review(
        rating=quality_score,
        stability=last_log.stability if last_log else None,
        difficulty=last_log.difficulty if last_log else None,
        elapsed_days=elapsed_days,
        reps=last_log.reps if last_log else 0,
        lapses=last_log.lapses if last_log else 0,
        state=last_log.state if last_log else 0,
        last_review_date=last_log.last_review_date if last_log else None,
    )

    # Create ReviewLog
    review_log = ReviewLog(
        card_id=card_id,
        review_date=today,
        quality_score=quality_score,
        next_review_date=scheduling.next_review_date,
        stability=scheduling.stability,
        difficulty=scheduling.difficulty,
        elapsed_days=scheduling.elapsed_days,
        scheduled_days=scheduling.scheduled_days,
        reps=scheduling.reps,
        lapses=scheduling.lapses,
        state=scheduling.state,
        last_review_date=scheduling.last_review_date,
    )
    db.add(review_log)
    await db.flush()
    await db.refresh(review_log)

    logger.info(
        f"Review submitted: card={card_id}, score={quality_score}, "
        f"next_review={scheduling.next_review_date}, state={scheduling.state}"
    )

    return review_log


async def get_due_cards(
    db: AsyncSession,
    target_date: date | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """
    Get cards that are due for review on or before the target date.

    A card is "due" if its latest ReviewLog has next_review_date <= target_date.
    Each card appears at most once (using the most recent review log).

    Args:
        db: Async database session
        target_date: The date to check (defaults to today)
        limit: Maximum number of cards to return

    Returns:
        List of dicts with 'card' (Card) and 'last_review' (ReviewLog) keys
    """
    if target_date is None:
        target_date = date.today()

    due_cards = []
    seen_card_ids = set()

    # Get cards whose latest review log indicates they're due
    # We use a DISTINCT ON pattern via a subquery approach:
    # For each card, get the review log with the latest review_date,
    # then filter those where next_review_date <= target_date
    latest_log_subq = (
        select(
            ReviewLog.card_id,
            func.max(ReviewLog.review_date).label("max_date"),
        )
        .group_by(ReviewLog.card_id)
        .subquery()
    )

    due_query = (
        select(Card, ReviewLog)
        .join(
            ReviewLog,
            and_(
                ReviewLog.card_id == Card.id,
                ReviewLog.review_date == latest_log_subq.c.max_date,
            ),
        )
        .where(ReviewLog.next_review_date <= target_date)
        .order_by(ReviewLog.next_review_date.asc())
        .limit(limit)
    )

    result = await db.execute(due_query)
    rows = result.all()

    for card, review_log in rows:
        if card.id not in seen_card_ids:
            due_cards.append({
                "card": card,
                "last_review": review_log,
            })
            seen_card_ids.add(card.id)

    return due_cards


async def get_card_review_history(
    db: AsyncSession,
    card_id: UUID,
    limit: int = 20,
) -> list[ReviewLog]:
    """Get the review history for a specific card."""
    query = (
        select(ReviewLog)
        .where(ReviewLog.card_id == card_id)
        .order_by(desc(ReviewLog.review_date))
        .limit(limit)
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_review_stats(db: AsyncSession) -> dict[str, int]:
    """Get overall review statistics."""
    today = date.today()

    # Total cards
    total_cards = await db.execute(select(func.count(Card.id)))
    total = total_cards.scalar() or 0

    # Cards with at least one review
    reviewed_cards = await db.execute(
        select(func.count(func.distinct(ReviewLog.card_id)))
    )
    reviewed = reviewed_cards.scalar() or 0

    # Due today
    due_result = await db.execute(
        select(func.count(func.distinct(ReviewLog.card_id))).where(
            ReviewLog.next_review_date <= today
        )
    )
    due = due_result.scalar() or 0

    # Total reviews
    total_reviews = await db.execute(select(func.count(ReviewLog.id)))
    reviews = total_reviews.scalar() or 0

    return {
        "total_cards": total,
        "reviewed_cards": reviewed,
        "due_today": due,
        "total_reviews": reviews,
    }
