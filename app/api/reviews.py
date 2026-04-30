"""
Ruminate-Engine API Router: Reviews (Phase 3)

POST /api/reviews/submit         - 提交复习评分
GET  /api/reviews/due            - 获取今日待复习卡片
GET  /api/reviews/stats          - 获取复习统计
GET  /api/reviews/cards/{id}/history - 获取某张卡片的复习历史
"""

import logging
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.schemas import (
    ReviewCreate,
    ReviewLogResponse,
    ReviewCardResponse,
    DailyReviewResponse,
    CardResponse,
    MessageResponse,
)
from app.services.review_service import (
    submit_review as submit_review_service,
    get_due_cards,
    get_card_review_history,
    get_review_stats,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


@router.post("/submit", response_model=ReviewLogResponse)
async def submit_review(
    card_id: UUID,
    data: ReviewCreate,
    db: AsyncSession = Depends(get_db),
) -> ReviewLogResponse:
    """
    提交复习评分。

    对一张知识卡片进行复习，提交评分后系统会通过 FSRS 算法
    自动计算下一次复习时间。

    评分说明:
    - 1 (Again): 完全不记得，需要重新学习
    - 2 (Hard): 想起来了但很困难
    - 3 (Good): 正常回忆起来
    - 4 (Easy): 轻松回忆起来
    """
    try:
        review_log = await submit_review_service(
            db=db,
            card_id=card_id,
            quality_score=data.quality_score,
        )
        return ReviewLogResponse.model_validate(review_log)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/due", response_model=DailyReviewResponse)
async def get_daily_due_cards(
    target_date: date | None = Query(None, description="目标日期（默认今天）"),
    limit: int = Query(50, ge=1, le=200, description="最大返回数量"),
    db: AsyncSession = Depends(get_db),
) -> DailyReviewResponse:
    """
    获取待复习卡片列表。

    返回所有 next_review_date <= target_date 的卡片，
    按到期日期升序排列（最紧急的排前面）。
    """
    due = target_date or date.today()
    due_cards = await get_due_cards(db=db, target_date=due, limit=limit)

    items = []
    for item in due_cards:
        card = item["card"]
        last_review = item["last_review"]
        items.append(
            ReviewCardResponse(
                card=CardResponse.model_validate(card),
                last_review=ReviewLogResponse.model_validate(last_review) if last_review else None,
            )
        )

    return DailyReviewResponse(
        date=due,
        total_due=len(items),
        cards=items,
    )


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    获取复习统计概览。

    返回总卡片数、已复习卡片数、今日待复习数、总复习次数。
    """
    stats = await get_review_stats(db)
    return stats


@router.get("/cards/{card_id}/history", response_model=list[ReviewLogResponse])
async def get_review_history(
    card_id: UUID,
    limit: int = Query(20, ge=1, le=100, description="返回最近 N 条记录"),
    db: AsyncSession = Depends(get_db),
) -> list[ReviewLogResponse]:
    """获取某张卡片的完整复习历史。"""
    history = await get_card_review_history(db=db, card_id=card_id, limit=limit)
    return [ReviewLogResponse.model_validate(log) for log in history]
