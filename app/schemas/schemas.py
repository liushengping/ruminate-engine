"""
Ruminate-Engine Pydantic Schemas

Input/Output validation for all API endpoints.
"""

from datetime import datetime, date
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl


# ============================================================
# Document Schemas
# ============================================================

class DocumentCreate(BaseModel):
    """Input schema for creating a document."""
    title: str = Field(..., min_length=1, max_length=500, description="文档标题")
    content: str = Field(..., min_length=1, description="文档正文内容")
    source_url: str | None = Field(None, max_length=2048, description="来源 URL")
    author: str | None = Field(None, max_length=200, description="作者")


class DocumentCreateFromURL(BaseModel):
    """Input schema for creating a document from a URL."""
    url: str = Field(..., description="要抓取的 URL")
    title: str | None = Field(None, max_length=500, description="自定义标题（可选，默认从页面提取）")
    author: str | None = Field(None, max_length=200, description="作者")


class DocumentResponse(BaseModel):
    """Output schema for a document."""
    id: UUID
    title: str
    content: str
    source_url: str | None
    author: str | None
    status: str
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    """Paginated list of documents."""
    total: int
    items: list[DocumentResponse]
    page: int
    page_size: int


# ============================================================
# Card Schemas
# ============================================================

class CardResponse(BaseModel):
    """Output schema for a card."""
    id: UUID
    doc_id: UUID
    content: str
    summary: str | None
    card_type: str
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class CardDetailResponse(CardResponse):
    """Detailed card output with document info."""
    document_title: str | None = None


class CardListResponse(BaseModel):
    """Paginated list of cards."""
    total: int
    items: list[CardResponse]
    page: int
    page_size: int


# ============================================================
# Link Schemas
# ============================================================

class LinkResponse(BaseModel):
    """Output schema for a link."""
    id: UUID
    source_card_id: UUID
    target_card_id: UUID
    relation_type: str
    is_approved: bool
    reasoning: str | None
    similarity_score: float | None
    created_at: datetime

    source_card_content: str | None = None
    target_card_content: str | None = None

    model_config = {"from_attributes": True}


class LinkApproveRequest(BaseModel):
    """Input schema for approving/rejecting a link."""
    is_approved: bool = Field(..., description="是否批准该关联")


class LinkListResponse(BaseModel):
    """Paginated list of links."""
    total: int
    items: list[LinkResponse]
    page: int
    page_size: int


# ============================================================
# Review Schemas
# ============================================================

class ReviewCreate(BaseModel):
    """Input schema for submitting a review."""
    quality_score: int = Field(
        ...,
        ge=1,
        le=4,
        description="复习评分: 1=Again, 2=Hard, 3=Good, 4=Easy",
    )


class ReviewLogResponse(BaseModel):
    """Output schema for a review log."""
    id: UUID
    card_id: UUID
    review_date: date
    quality_score: int
    next_review_date: date
    stability: float | None
    difficulty: float | None
    state: int | None

    model_config = {"from_attributes": True}


class ReviewCardResponse(BaseModel):
    """Schema for cards due for review."""
    card: CardResponse
    last_review: ReviewLogResponse | None = None


class DailyReviewResponse(BaseModel):
    """Response for daily review cards."""
    date: date
    total_due: int
    cards: list[ReviewCardResponse]


# ============================================================
# Chat Schemas
# ============================================================

class ChatRequest(BaseModel):
    """Input schema for chat/RAG query."""
    message: str = Field(..., min_length=1, description="用户问题")
    top_k: int = Field(10, ge=1, le=50, description="检索的 Card 数量")


class ChatMessage(BaseModel):
    """A single chat message."""
    role: str
    content: str


class ChatResponse(BaseModel):
    """Output schema for chat response."""
    answer: str
    sources: list[CardResponse] = Field(default_factory=list, description="引用的知识卡片")


# ============================================================
# Common Schemas
# ============================================================

class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: str | None = None


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: str | None = None
