"""
Ruminate-Engine API Router: Documents (Phase 1)

POST /api/documents - Create document and trigger async processing
GET  /api/documents - List all documents
GET  /api/documents/{id} - Get document detail
GET  /api/documents/{id}/cards - Get cards for a document
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Document, Card
from app.schemas.schemas import (
    DocumentCreate,
    DocumentResponse,
    DocumentListResponse,
    CardResponse,
    CardListResponse,
    MessageResponse,
)
from app.tasks.ingestion import process_document

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("", response_model=DocumentResponse, status_code=201)
async def create_document(
    data: DocumentCreate,
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """
    Create a new document and trigger async processing.

    The document will be parsed by a Celery worker which will:
    1. Split the document into 3-5 knowledge cards using LLM
    2. Generate embeddings for each card
    3. Store cards in the database
    """
    document = Document(
        title=data.title,
        content=data.content,
        source_url=data.source_url,
        author=data.author,
        status="pending",
    )
    db.add(document)
    await db.flush()
    await db.refresh(document)

    # Trigger async processing
    try:
        process_document.delay(str(document.id))
        logger.info(f"Document {document.id} created, processing task dispatched")
    except Exception as e:
        logger.error(f"Failed to dispatch processing task: {e}")
        # Document is still saved, processing can be retried later

    return DocumentResponse.model_validate(document)


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: str | None = Query(None, description="按状态过滤: pending/processed/failed"),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    """List all documents with pagination."""
    query = select(Document).order_by(Document.created_at.desc())
    count_query = select(func.count(Document.id))

    if status:
        query = query.where(Document.status == status)
        count_query = count_query.where(Document.status == status)

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        total=total,
        items=[DocumentResponse.model_validate(doc) for doc in documents],
        page=page,
        page_size=page_size,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """Get a single document by ID."""
    query = select(Document).where(Document.id == document_id)
    result = await db.execute(query)
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentResponse.model_validate(document)


@router.get("/{document_id}/cards", response_model=CardListResponse)
async def get_document_cards(
    document_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> CardListResponse:
    """Get all cards for a specific document."""
    # Verify document exists
    doc_query = select(Document).where(Document.id == document_id)
    doc_result = await db.execute(doc_query)
    if not doc_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Document not found")

    query = select(Card).where(Card.doc_id == document_id).order_by(Card.created_at)
    count_query = select(func.count(Card.id)).where(Card.doc_id == document_id)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    cards = result.scalars().all()

    return CardListResponse(
        total=total,
        items=[CardResponse.model_validate(card) for card in cards],
        page=page,
        page_size=page_size,
    )
