"""
Ruminate-Engine Celery Task: Document Ingestion

Processes documents by:
1. Calling LLM to split document into 3-5 Cards
2. Generating embeddings for each Card
3. Storing Cards with vectors in the database
"""

import json
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.models.models import Document, Card, DocumentStatus
from app.prompts import DOCUMENT_SPLIT_PROMPT
from app.services.llm_service import get_llm, generate_embeddings
from app.tasks.auto_linking import find_card_links

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_sync_db():
    """Create a synchronous database session for Celery worker."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session, sessionmaker

    engine = create_engine(settings.DATABASE_SYNC_URL, pool_size=5)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_document(self, document_id: str) -> dict:
    """
    Process a document: split into cards, generate embeddings, store in DB.

    Args:
        document_id: UUID string of the document to process

    Returns:
        Dict with processing results
    """
    logger.info(f"Starting document processing: {document_id}")

    db = _get_sync_db()
    try:
        # Fetch document
        document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
        if not document:
            logger.error(f"Document not found: {document_id}")
            return {"error": "Document not found"}

        # Update status to processing
        document.status = DocumentStatus.PROCESSED
        db.commit()

        # Call LLM to split document into cards
        llm = get_llm(temperature=0.2)
        prompt = DOCUMENT_SPLIT_PROMPT.format(
            title=document.title,
            content=document.content[:15000],  # Truncate very long documents
        )

        response = llm.invoke(prompt)
        response_text = response.content

        # Parse JSON from response
        cards_data = _parse_llm_json_response(response_text)
        if not cards_data:
            logger.error(f"Failed to parse LLM response for document {document_id}")
            document.status = DocumentStatus.FAILED
            db.commit()
            return {"error": "Failed to parse LLM response"}

        # Limit to 3-5 cards
        cards_data = cards_data[:5]

        # Generate embeddings for all card contents
        card_contents = [c["content"] for c in cards_data]
        try:
            import asyncio
            loop = asyncio.new_event_loop()
            vectors = loop.run_until_complete(generate_embeddings(card_contents))
            loop.close()
        except Exception as e:
            logger.warning(f"Embedding generation failed: {e}, using empty vectors")
            vectors = [[] for _ in card_contents]

        # Create Card records
        created_cards = []
        for i, card_data in enumerate(cards_data):
            card = Card(
                doc_id=document.id,
                content=card_data["content"],
                summary=card_data.get("summary", ""),
                card_type=card_data.get("card_type", "concept"),
                vector=vectors[i] if vectors[i] else None,
            )
            db.add(card)
            created_cards.append(card)

        db.commit()

        # Refresh to get IDs
        for card in created_cards:
            db.refresh(card)

        logger.info(
            f"Document {document_id} processed: {len(created_cards)} cards created"
        )

        # Trigger auto-linking for each newly created card
        for card in created_cards:
            if card.vector:  # Only trigger if vector was generated
                try:
                    find_card_links.delay(str(card.id))
                    logger.info(f"Auto-linking task dispatched for card {card.id}")
                except Exception as e:
                    logger.warning(f"Failed to dispatch auto-linking for card {card.id}: {e}")

        return {
            "document_id": document_id,
            "cards_created": len(created_cards),
            "card_ids": [str(c.id) for c in created_cards],
        }

    except Exception as exc:
        logger.error(f"Error processing document {document_id}: {exc}", exc_info=True)
        # Update document status to failed
        try:
            document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
            if document:
                document.status = DocumentStatus.FAILED
                db.commit()
        except Exception:
            pass
        raise self.retry(exc=exc)
    finally:
        db.close()


def _parse_llm_json_response(text: str) -> list[dict] | None:
    """
    Parse JSON array from LLM response, handling markdown code blocks.
    """
    text = text.strip()

    # Try to extract JSON from markdown code block
    if "```json" in text:
        start = text.index("```json") + 7
        end = text.index("```", start)
        text = text[start:end].strip()
    elif "```" in text:
        start = text.index("```") + 3
        end = text.index("```", start)
        text = text[start:end].strip()

    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
        return None
    except json.JSONDecodeError:
        logger.error(f"JSON parse error: {text[:200]}")
        return None
