"""
Ruminate-Engine Celery Task: Auto-Linking (Phase 2)

When a new Card is created:
1. Search pgvector for similar cards (cosine similarity > 0.85)
2. For each similar card, call LLM to judge the relationship
3. Create Link records with is_approved=False for user review
"""

import logging
import uuid

from sqlalchemy import select, and_

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.models.models import Card, Link
from app.services.vector_search import search_similar_cards_sync
from app.services.linking_service import judge_card_relation

logger = logging.getLogger(__name__)
settings = get_settings()

# Configurable thresholds
SIMILARITY_THRESHOLD = 0.85
MAX_CANDIDATES = 10


def _get_sync_db():
    """Create a synchronous database session for Celery worker."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session, sessionmaker

    engine = create_engine(settings.DATABASE_SYNC_URL, pool_size=5)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def find_card_links(self, card_id: str) -> dict:
    """
    Find and create links for a newly created card.

    Workflow:
    1. Fetch the card and its vector
    2. Search for similar cards in pgvector
    3. For each candidate, use LLM to judge the relationship
    4. Create pending Link records

    Args:
        card_id: UUID string of the newly created card

    Returns:
        Dict with the number of links created
    """
    logger.info(f"Starting auto-linking for card: {card_id}")

    db = _get_sync_db()
    try:
        # Fetch the source card
        card = db.query(Card).filter(Card.id == uuid.UUID(card_id)).first()
        if not card:
            logger.error(f"Card not found: {card_id}")
            return {"error": "Card not found"}

        if not card.vector:
            logger.info(f"Card {card_id} has no vector, skipping auto-linking")
            return {"links_created": 0, "reason": "no_vector"}

        # Search for similar cards
        similar_cards = search_similar_cards_sync(
            db_sync=db,
            query_vector=card.vector,
            top_k=MAX_CANDIDATES,
            similarity_threshold=SIMILARITY_THRESHOLD,
            exclude_card_id=card.id,
        )

        if not similar_cards:
            logger.info(f"No similar cards found for {card_id}")
            return {"links_created": 0, "candidates_found": 0}

        logger.info(
            f"Found {len(similar_cards)} similar cards for {card_id}, "
            f"starting LLM judgment..."
        )

        # Check for existing links to avoid duplicates
        existing_targets = set()
        existing_links = db.query(Link.target_card_id).filter(
            Link.source_card_id == card.id
        ).all()
        for link in existing_links:
            existing_targets.add(link.target_card_id)

        links_created = 0
        for candidate in similar_cards:
            target_id = candidate["card_id"]

            # Skip if link already exists
            if target_id in existing_targets:
                continue

            # Also check reverse direction
            reverse_exists = db.query(Link.id).filter(
                and_(
                    Link.source_card_id == target_id,
                    Link.target_card_id == card.id,
                )
            ).first()
            if reverse_exists:
                continue

            # Call LLM to judge relationship
            judgment = judge_card_relation(
                card_a_content=card.content,
                card_a_summary=card.summary or "",
                card_b_content=candidate["content"],
                card_b_summary=candidate["summary"] or "",
                similarity_score=candidate["similarity_score"],
            )

            if not judgment:
                logger.warning(
                    f"Failed to judge relation between {card_id} and {target_id}"
                )
                continue

            # Create Link record (pending approval)
            link = Link(
                source_card_id=card.id,
                target_card_id=target_id,
                relation_type=judgment["relation_type"],
                is_approved=False,
                reasoning=judgment["reasoning"],
                similarity_score=candidate["similarity_score"],
            )
            db.add(link)
            links_created += 1
            logger.info(
                f"Link created: {card_id} --{judgment['relation_type']}--> {target_id} "
                f"(similarity={candidate['similarity_score']:.4f})"
            )

        db.commit()

        logger.info(
            f"Auto-linking complete for {card_id}: {links_created} links created"
        )

        return {
            "card_id": card_id,
            "candidates_found": len(similar_cards),
            "links_created": links_created,
        }

    except Exception as exc:
        logger.error(f"Error in auto-linking for {card_id}: {exc}", exc_info=True)
        raise self.retry(exc=exc)
    finally:
        db.close()
