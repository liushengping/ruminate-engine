"""
Ruminate-Engine API Router: Chat (Phase 4)

POST /api/chat          - RAG 问答（普通响应）
POST /api/chat/stream   - RAG 问答（SSE 流式响应）
"""

import json
import logging

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.schemas import ChatRequest, ChatResponse, CardResponse
from app.services.rag_service import rag_chat, rag_chat_stream

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """
    RAG 问答接口。

    将用户问题向量化，从知识库中检索相关卡片，
    注入上下文后由 LLM 生成回答。

    返回完整的回答和引用的知识卡片来源。
    """
    result = await rag_chat(
        db=db,
        message=data.message,
        top_k=data.top_k,
    )

    # Convert sources to CardResponse format
    source_cards = [
        CardResponse(
            id=s["card_id"],
            doc_id=s["doc_id"],
            content=s["content"],
            summary=s["summary"],
            card_type=s["card_type"],
        )
        for s in result["sources"]
    ]

    return ChatResponse(
        answer=result["answer"],
        sources=source_cards,
    )


@router.post("/stream")
async def chat_stream(
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    RAG 问答接口（SSE 流式响应）。

    与 /api/chat 功能相同，但使用 Server-Sent Events 流式返回，
    前端可以实时显示生成的回答。

    流式格式:
    - 普通 text 事件: 回答的文本片段
    - 最后一个特殊标记: `__SOURCES__:` + JSON，包含引用来源
    """
    async def event_generator():
        try:
            async for chunk in rag_chat_stream(
                db=db,
                message=data.message,
                top_k=data.top_k,
            ):
                # Check if this is the sources marker
                if chunk.strip().startswith("__SOURCES__:"):
                    # Send sources as a special event
                    sources_json = chunk.strip().replace("__SOURCES__:", "", 1)
                    yield f"event: sources\ndata: {sources_json}\n\n"
                else:
                    # Send as regular text event
                    yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"

            # Send done event
            yield "event: done\ndata: {}\n\n"
        except Exception as e:
            logger.error(f"Stream error: {e}", exc_info=True)
            error_msg = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"event: error\ndata: {error_msg}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )
