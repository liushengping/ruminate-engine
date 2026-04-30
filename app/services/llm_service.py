"""
Ruminate-Engine LLM Service

Unified interface for LLM calls, supporting OpenAI and Ollama providers.
"""

import json
import logging
from typing import Any

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.chat_models import ChatOllama
from langchain_community.embeddings import OllamaEmbeddings

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


def get_llm(temperature: float = 0.3) -> Any:
    """Get LLM instance based on configured provider."""
    if settings.LLM_PROVIDER == "openai":
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=temperature,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
        )
    elif settings.LLM_PROVIDER == "ollama":
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            temperature=temperature,
            base_url=settings.OLLAMA_BASE_URL,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.LLM_PROVIDER}")


def get_embeddings() -> Any:
    """Get embedding model instance based on configured provider."""
    if settings.LLM_PROVIDER == "openai":
        return OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
        )
    elif settings.LLM_PROVIDER == "ollama":
        return OllamaEmbeddings(
            model=settings.OLLAMA_EMBEDDING_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.LLM_PROVIDER}")


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts."""
    embeddings = get_embeddings()
    vectors = await embeddings.aembed_documents(texts)
    return vectors


async def generate_embedding(text: str) -> list[float]:
    """Generate embedding for a single text."""
    embeddings = get_embeddings()
    vector = await embeddings.aembed_query(text)
    return vector
