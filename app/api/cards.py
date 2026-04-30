"""
Ruminate-Engine API Router: Cards (Phase 1 base + Phase 3 review endpoint placeholder)
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Card
from app.schemas.schemas import (
    CardResponse,
    CardDetailResponse,
    CardListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/cards", tags=["Cards"])


@router.get("", response_model=CardListResponse)
async def list_cards(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    card_type: str | None = Query(None, description="按类型过滤: concept/fact/opinion"),
    db: AsyncSession = Depends(get_db),
) -> CardListResponse:
    """List all cards with pagination and optional type filter."""
    query = select(Card).order_by(Card.created_at.desc())
    count_query = select(func.count(Card.id))

    if card_type:
        query = query.where(Card.card_type == card_type)
        count_query = count_query.where(Card.card_type == card_type)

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


@router.get("/{card_id}", response_model=CardDetailResponse)
async def get_card(
    card_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> CardDetailResponse:
    """Get a single card by ID with document info."""
    query = select(Card).where(Card.id == card_id)
    result = await db.execute(query)
    card = result.scalar_one_or_none()

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    response = CardDetailResponse.model_validate(card)
    if card.document:
        response.document_title = card.document.title
    return response
