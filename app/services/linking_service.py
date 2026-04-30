"""
Ruminate-Engine Linking Service

Handles LLM-based relation judgment between cards.
"""

import json
import logging
from typing import Any

from app.prompts import LINK_JUDGMENT_PROMPT
from app.services.llm_service import get_llm

logger = logging.getLogger(__name__)


def judge_card_relation(
    card_a_content: str,
    card_a_summary: str,
    card_b_content: str,
    card_b_summary: str,
    similarity_score: float,
) -> dict[str, str] | None:
    """
    Use LLM to judge the relationship between two cards.

    Args:
        card_a_content: Source card content
        card_a_summary: Source card summary
        card_b_content: Target card content
        card_b_summary: Target card summary
        similarity_score: Cosine similarity between the two cards

    Returns:
        Dict with 'relation_type' and 'reasoning', or None if parsing fails.
    """
    llm = get_llm(temperature=0.1)

    prompt = LINK_JUDGMENT_PROMPT.format(
        card_a_content=card_a_content[:1000],
        card_a_summary=card_a_summary or "",
        card_b_content=card_b_content[:1000],
        card_b_summary=card_b_summary or "",
        similarity_score=f"{similarity_score:.4f}",
    )

    try:
        response = llm.invoke(prompt)
        result = _parse_link_response(response.content)
        return result
    except Exception as e:
        logger.error(f"LLM relation judgment failed: {e}")
        return None


def _parse_link_response(text: str) -> dict[str, str] | None:
    """Parse LLM response for link judgment."""
    text = text.strip()

    # Extract JSON from markdown code block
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
        if isinstance(data, dict) and "relation_type" in data:
            # Validate relation_type
            if data["relation_type"] in ("supports", "contradicts", "relates"):
                return {
                    "relation_type": data["relation_type"],
                    "reasoning": data.get("reasoning", ""),
                }
        return None
    except json.JSONDecodeError:
        logger.error(f"Link response parse error: {text[:200]}")
        return None
