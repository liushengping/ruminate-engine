"""
Ruminate-Engine SQLAlchemy Data Models

Core entities: Document, Card, Link, ReviewLog
"""

import uuid
from datetime import datetime, date
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, String, Text, DateTime, Date, Integer, Float,
    ForeignKey, Boolean, Enum,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.core.database import Base


class DocumentStatus(str, PyEnum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class CardType(str, PyEnum):
    CONCEPT = "concept"
    FACT = "fact"
    OPINION = "opinion"


class RelationType(str, PyEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    RELATES = "relates"


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    source_url = Column(String(2048), nullable=True)
    author = Column(String(200), nullable=True)
    status = Column(
        Enum(DocumentStatus, name="document_status"),
        default=DocumentStatus.PENDING,
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    cards = relationship("Card", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document(id={self.id}, title='{self.title[:50]}', status={self.status})>"


class Card(Base):
    __tablename__ = "cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    vector = Column(Vector(1536), nullable=True)  # pgvector field; adjust dimension to match your embedding model (1536 for OpenAI, 768 for nomic-embed-text)
    card_type = Column(
        Enum(CardType, name="card_type"),
        default=CardType.CONCEPT,
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="cards")
    review_logs = relationship("ReviewLog", back_populates="card", cascade="all, delete-orphan")
    source_links = relationship(
        "Link", foreign_keys="Link.source_card_id", back_populates="source_card"
    )
    target_links = relationship(
        "Link", foreign_keys="Link.target_card_id", back_populates="target_card"
    )

    def __repr__(self):
        return f"<Card(id={self.id}, type={self.card_type}, content='{self.content[:50]}')>"


class Link(Base):
    __tablename__ = "links"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_card_id = Column(UUID(as_uuid=True), ForeignKey("cards.id", ondelete="CASCADE"), nullable=False, index=True)
    target_card_id = Column(UUID(as_uuid=True), ForeignKey("cards.id", ondelete="CASCADE"), nullable=False, index=True)
    relation_type = Column(
        Enum(RelationType, name="relation_type"),
        nullable=False,
    )
    is_approved = Column(Boolean, default=False, nullable=False, index=True)
    reasoning = Column(Text, nullable=True)  # LLM's explanation for the link
    similarity_score = Column(Float, nullable=True)  # cosine similarity score
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    source_card = relationship("Card", foreign_keys=[source_card_id], back_populates="source_links")
    target_card = relationship("Card", foreign_keys=[target_card_id], back_populates="target_links")

    def __repr__(self):
        return f"<Link(id={self.id}, {self.source_card_id} --{self.relation_type}--> {self.target_card_id}, approved={self.is_approved})>"


class ReviewLog(Base):
    __tablename__ = "review_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    card_id = Column(UUID(as_uuid=True), ForeignKey("cards.id", ondelete="CASCADE"), nullable=False, index=True)
    review_date = Column(Date, default=date.today, nullable=False, index=True)
    quality_score = Column(Integer, nullable=False)  # FSRS rating: 1(Again), 2(Hard), 3(Good), 4(Easy)
    next_review_date = Column(Date, nullable=False, index=True)
    # FSRS state fields
    stability = Column(Float, nullable=True)
    difficulty = Column(Float, nullable=True)
    elapsed_days = Column(Integer, nullable=True)
    last_elapsed_days = Column(Integer, nullable=True)
    scheduled_days = Column(Integer, nullable=True)
    reps = Column(Integer, nullable=True)
    lapses = Column(Integer, nullable=True)
    state = Column(Integer, nullable=True)  # 0=New, 1=Learning, 2=Review, 3=Relearning
    last_review_date = Column(Date, nullable=True)

    # Relationships
    card = relationship("Card", back_populates="review_logs")

    def __repr__(self):
        return f"<ReviewLog(id={self.id}, card_id={self.card_id}, score={self.quality_score}, next={self.next_review_date})>"
