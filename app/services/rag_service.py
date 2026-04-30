"""
Ruminate-Engine RAG Service

Retrieval-Augmented Generation pipeline:
1. Embed user query
2. Retrieve relevant Cards from pgvector
3. Build context from retrieved Cards
4. Generate answer via LLM with streaming support
"""

import logging
from typing import Any, AsyncGenerator

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser

from app.core.config import get_settings
from app.prompts import RAG_SYSTEM_PROMPT
from app.services.llm_service import get_llm, generate_embedding
from app.services.vector_search import search_similar_cards

logger = logging.getLogger(__name__)
settings = get_settings()

# Lower threshold for RAG retrieval (vs 0.85 for auto-linking)
RAG_SIMILARITY_THRESHOLD = 0.3
RAG_DEFAULT_TOP_K = 10


def _build_context_from_cards(cards: list[dict[str, Any]]) -> str:
    """Build a formatted context string from retrieved cards."""
    if not cards:
        return "（未找到相关知识卡片）"

    context_parts = []
    for i, card in enumerate(cards, 1):
        part = f"[卡片 {i}] (类型: {card['card_type']}, 相似度: {card['similarity_score']:.2f})\n"
        part += f"摘要: {card['summary'] or '无'}\n"
        part += f"内容: {card['content']}\n"
        context_parts.append(part)

    return "\n---\n".join(context_parts)


def _build_sources_list(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build sources list for response."""
    return [
        {
            "card_id": str(card["card_id"]),
            "doc_id": str(card.get("doc_id", "")),
            "content": card["content"][:200],
            "summary": card["summary"],
            "card_type": card["card_type"],
            "similarity_score": card["similarity_score"],
        }
        for card in cards
    ]


async def rag_chat(
    db: Any,
    message: str,
    top_k: int = RAG_DEFAULT_TOP_K,
) -> dict[str, Any]:
    """
    Perform RAG chat: retrieve relevant cards and generate an answer.

    Args:
        db: Async database session
        message: User's question
        top_k: Number of cards to retrieve

    Returns:
        Dict with 'answer' (str) and 'sources' (list)
    """
    # Step 1: Embed the user query
    query_vector = await generate_embedding(message)

    # Step 2: Retrieve relevant cards
    cards = await search_similar_cards(
        db=db,
        query_vector=query_vector,
        top_k=top_k,
        similarity_threshold=RAG_SIMILARITY_THRESHOLD,
    )

    logger.info(f"RAG: retrieved {len(cards)} cards for query: {message[:50]}...")

    # Step 3: Build context
    context = _build_context_from_cards(cards)

    # Step 4: Generate answer via LLM
    llm = get_llm(temperature=0.3)

    system_prompt = RAG_SYSTEM_PROMPT.format(context=context)
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=system_prompt),
        HumanMessage(content=message),
    ])

    chain = prompt | llm | StrOutputParser()
    answer = await chain.ainvoke({})

    # Step 5: Build response
    sources = _build_sources_list(cards)

    return {
        "answer": answer,
        "sources": sources,
    }


async def rag_chat_stream(
    db: Any,
    message: str,
    top_k: int = RAG_DEFAULT_TOP_K,
) -> AsyncGenerator[str, None]:
    """
    Perform RAG chat with streaming response.

    Yields chunks of the answer as they are generated.
    After the answer is complete, yields a special JSON line with sources.

    Args:
        db: Async database session
        message: User's question
        top_k: Number of cards to retrieve

    Yields:
        str: Chunks of the generated answer, then a JSON sources line
    """
    # Step 1: Embed the user query
    query_vector = await generate_embedding(message)

    # Step 2: Retrieve relevant cards
    cards = await search_similar_cards(
        db=db,
        query_vector=query_vector,
        top_k=top_k,
        similarity_threshold=RAG_SIMILARITY_THRESHOLD,
    )

    logger.info(f"RAG stream: retrieved {len(cards)} cards for query: {message[:50]}...")

    # Step 3: Build context
    context = _build_context_from_cards(cards)

    # Step 4: Stream answer via LLM
    llm = get_llm(temperature=0.3)

    system_prompt = RAG_SYSTEM_PROMPT.format(context=context)
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=system_prompt),
        HumanMessage(content=message),
    ])

    chain = prompt | llm | StrOutputParser()

    async for chunk in chain.astream({}):
        yield chunk

    # Step 5: Yield sources as a special JSON line
    sources = _build_sources_list(cards)
    import json
    yield f"\n\n__SOURCES__:{json.dumps(sources, ensure_ascii=False)}"
