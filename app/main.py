"""
Ruminate-Engine - Personal Knowledge Ruminating Engine

FastAPI application entry point.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.api.documents import router as documents_router
from app.api.cards import router as cards_router
from app.api.links import router as links_router
from app.api.chat import router as chat_router
from app.api.reviews import router as reviews_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info(f"🧠 {settings.APP_NAME} starting up...")
    logger.info(f"   LLM Provider: {settings.LLM_PROVIDER}")
    logger.info(f"   Database: {settings.DATABASE_URL.split('@')[-1]}")
    logger.info(f"   Redis: {settings.REDIS_URL}")
    yield
    logger.info(f"🧠 {settings.APP_NAME} shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    description="个人知识反刍引擎 - Personal Knowledge Ruminating Engine",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(documents_router)
app.include_router(cards_router)
app.include_router(links_router)
app.include_router(reviews_router)
app.include_router(chat_router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": "0.1.0",
        "status": "running",
        "llm_provider": settings.LLM_PROVIDER,
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check."""
    return {"status": "healthy"}
