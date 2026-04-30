"""
Ruminate-Engine API Router: Links (Phase 2)

GET  /api/links/pending       - 获取待审核的链接列表
GET  /api/links               - 获取所有链接（支持分页和过滤）
GET  /api/links/{link_id}     - 获取单个链接详情
POST /api/links/{link_id}/review - 审核链接（批准/拒绝）
POST /api/links/batch-review  - 批量审核链接
GET  /api/cards/{card_id}/links - 获取某张卡片的所有关联
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.models import Link, Card
from app.schemas.schemas import (
    LinkResponse,
    LinkApproveRequest,
    LinkListResponse,
    MessageResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/links", tags=["Links"])


@router.get("/pending", response_model=LinkListResponse)
async def get_pending_links(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    relation_type: str | None = Query(None, description="按关系类型过滤: supports/contradicts/relates"),
    db: AsyncSession = Depends(get_db),
) -> LinkListResponse:
    """
    获取待审核的链接列表。

    返回所有 is_approved=False 的 Link，附带源卡片和目标卡片的内容摘要。
    """
    query = (
        select(Link)
        .where(Link.is_approved == False)  # noqa: E712
        .order_by(Link.created_at.desc())
    )
    count_query = (
        select(func.count(Link.id))
        .where(Link.is_approved == False)  # noqa: E712
    )

    if relation_type:
        query = query.where(Link.relation_type == relation_type)
        count_query = count_query.where(Link.relation_type == relation_type)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    links = result.scalars().all()

    # Enrich with card content
    items = []
    for link in links:
        # Fetch source and target card content
        source_card = await db.execute(
            select(Card.content, Card.summary).where(Card.id == link.source_card_id)
        )
        target_card = await db.execute(
            select(Card.content, Card.summary).where(Card.id == link.target_card_id)
        )
        source_row = source_card.first()
        target_row = target_card.first()

        response = LinkResponse.model_validate(link)
        if source_row:
            response.source_card_content = source_row.content[:200]
        if target_row:
            response.target_card_content = target_row.content[:200]
        items.append(response)

    return LinkListResponse(
        total=total,
        items=items,
        page=page,
        page_size=page_size,
    )


@router.get("", response_model=LinkListResponse)
async def list_links(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_approved: bool | None = Query(None, description="按审核状态过滤"),
    relation_type: str | None = Query(None, description="按关系类型过滤"),
    db: AsyncSession = Depends(get_db),
) -> LinkListResponse:
    """获取所有链接，支持分页和过滤。"""
    query = select(Link).order_by(Link.created_at.desc())
    count_query = select(func.count(Link.id))

    if is_approved is not None:
        query = query.where(Link.is_approved == is_approved)
        count_query = count_query.where(Link.is_approved == is_approved)

    if relation_type:
        query = query.where(Link.relation_type == relation_type)
        count_query = count_query.where(Link.relation_type == relation_type)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    links = result.scalars().all()

    items = []
    for link in links:
        source_card = await db.execute(
            select(Card.content, Card.summary).where(Card.id == link.source_card_id)
        )
        target_card = await db.execute(
            select(Card.content, Card.summary).where(Card.id == link.target_card_id)
        )
        source_row = source_card.first()
        target_row = target_card.first()

        response = LinkResponse.model_validate(link)
        if source_row:
            response.source_card_content = source_row.content[:200]
        if target_row:
            response.target_card_content = target_row.content[:200]
        items.append(response)

    return LinkListResponse(
        total=total,
        items=items,
        page=page,
        page_size=page_size,
    )


@router.get("/{link_id}", response_model=LinkResponse)
async def get_link(
    link_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> LinkResponse:
    """获取单个链接详情。"""
    query = select(Link).where(Link.id == link_id)
    result = await db.execute(query)
    link = result.scalar_one_or_none()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    # Enrich with card content
    source_card = await db.execute(
        select(Card.content, Card.summary).where(Card.id == link.source_card_id)
    )
    target_card = await db.execute(
        select(Card.content, Card.summary).where(Card.id == link.target_card_id)
    )
    source_row = source_card.first()
    target_row = target_card.first()

    response = LinkResponse.model_validate(link)
    if source_row:
        response.source_card_content = source_row.content[:200]
    if target_row:
        response.target_card_content = target_row.content[:200]

    return response


@router.post("/{link_id}/review", response_model=LinkResponse)
async def review_link(
    link_id: UUID,
    data: LinkApproveRequest,
    db: AsyncSession = Depends(get_db),
) -> LinkResponse:
    """
    审核单个链接：批准或拒绝。

    - is_approved=true: 批准该关联，后续可用于 RAG 检索
    - is_approved=false: 拒绝该关联
    """
    query = select(Link).where(Link.id == link_id)
    result = await db.execute(query)
    link = result.scalar_one_or_none()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    link.is_approved = data.is_approved
    await db.flush()
    await db.refresh(link)

    logger.info(f"Link {link_id} {'approved' if data.is_approved else 'rejected'}")

    return LinkResponse.model_validate(link)


@router.post("/batch-review", response_model=MessageResponse)
async def batch_review_links(
    link_ids: list[UUID],
    is_approved: bool,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    批量审核链接。

    一次性批准或拒绝多个链接。
    """
    if not link_ids:
        raise HTTPException(status_code=400, detail="link_ids cannot be empty")

    query = select(Link).where(Link.id.in_(link_ids))
    result = await db.execute(query)
    links = result.scalars().all()

    if not links:
        raise HTTPException(status_code=404, detail="No links found with given IDs")

    updated_count = 0
    for link in links:
        link.is_approved = is_approved
        updated_count += 1

    await db.flush()

    action = "approved" if is_approved else "rejected"
    logger.info(f"Batch {action}: {updated_count} links")

    return MessageResponse(
        message=f"Successfully {action} {updated_count} links",
        detail=f"Link IDs: {[str(l.id) for l in links]}",
    )
