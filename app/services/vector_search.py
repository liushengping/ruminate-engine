"""
Ruminate-Engine Vector Search Service

Provides pgvector-based similarity search for Cards.
"""

import logging
from uuid import UUID
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_SEARCH_SQL_TEMPLATE = """
    SELECT
        c.id AS card_id,
        c.doc_id AS doc_id,
        c.content,
        c.summary,
        c.card_type,
        1 - (c.vector <=> :vector_str::vector) AS similarity_score
    FROM cards c
    WHERE c.vector IS NOT NULL
      AND (c.vector <=> :vector_str::vector) < :max_distance
      {exclude_clause}
    ORDER BY c.vector <=> :vector_str::vector
    LIMIT :limit
"""


def _build_result(row) -> dict[str, Any]:
    """Convert a database row to a result dict."""
    return {
        "card_id": row.card_id,
        "doc_id": row.doc_id,
        "content": row.content,
        "summary": row.summary,
        "card_type": row.card_type,
        "similarity_score": float(row.similarity_score),
    }


async def search_similar_cards(
    db: AsyncSession,
    query_vector: list[float],
    top_k: int = 10,
    similarity_threshold: float = 0.85,
    exclude_card_id: UUID | None = None,
) -> list[dict[str, Any]]:
    """
    Search for cards similar to the given vector using pgvector cosine distance.

    Args:
        db: Async database session
        query_vector: The embedding vector to search against
        top_k: Maximum number of results
        similarity_threshold: Minimum cosine similarity (0-1)
        exclude_card_id: Optional card ID to exclude from results

    Returns:
        List of dicts with card_id, doc_id, content, summary, similarity_score
    """
    max_distance = 1.0 - similarity_threshold
    vector_str = "[" + ",".join(str(v) for v in query_vector) + "]"

    exclude_clause = ""
    params: dict[str, Any] = {
        "vector_str": vector_str,
        "max_distance": max_distance,
        "limit": top_k,
    }

    if exclude_card_id:
        exclude_clause = "AND c.id != :exclude_id"
        params["exclude_id"] = exclude_card_id

    sql = text(_SEARCH_SQL_TEMPLATE.format(exclude_clause=exclude_clause))
    result = await db.execute(sql, params)

    return [_build_result(row) for row in result.fetchall()]


def search_similar_cards_sync(
    db_sync,
    query_vector: list[float],
    top_k: int = 10,
    similarity_threshold: float = 0.85,
    exclude_card_id: UUID | None = None,
) -> list[dict[str, Any]]:
    """
    Synchronous version of search_similar_cards for use in Celery workers.
    """
    max_distance = 1.0 - similarity_threshold
    vector_str = "[" + ",".join(str(v) for v in query_vector) + "]"

    exclude_clause = ""
    params: dict[str, Any] = {
        "vector_str": vector_str,
        "max_distance": max_distance,
        "limit": top_k,
    }

    if exclude_card_id:
        exclude_clause = "AND c.id != :exclude_id"
        params["exclude_id"] = exclude_card_id

    sql = text(_SEARCH_SQL_TEMPLATE.format(exclude_clause=exclude_clause))
    result = db_sync.execute(sql, params)

    return [_build_result(row) for row in result.fetchall()]
