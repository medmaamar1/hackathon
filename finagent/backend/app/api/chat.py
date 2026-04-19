"""
app/api/chat.py

Streaming chat endpoint using Server-Sent Events (SSE).
The agent graph runs async and yields tokens as they arrive.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.agent.graph import AgentState, get_compiled_graph
from app.api.auth import get_current_user
from app.config import get_settings
from app.memory.episodic import EpisodicMemory
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None
    document_id: str | None = None   # optional uploaded doc to reference


class ChatResponse(BaseModel):
    session_id: str
    message: str
    intent: str
    sources: list[dict] = []
    tool_outputs: list[dict] = []
    token_usage: dict = {}


@router.post("/chat/stream")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def chat_stream(
    request: Request,
    body: ChatRequest,
    # current_user: User = Depends(get_current_user),
):
    """
    Streaming chat endpoint.
    Returns Server-Sent Events with incremental response tokens.
    
    SSE format:
      data: {"type": "token", "content": "Hello"}
      data: {"type": "done", "session_id": "...", "intent": "explain", "sources": [...]}
      data: {"type": "error", "message": "..."}
    """
    session_id = body.session_id or str(uuid.uuid4())
    # Mock user for local testing without auth
    from app.models.user import User
    mock_user = User(id=1, email="guest@example.com", name="Guest")

    return StreamingResponse(
        _stream_response(body, session_id, mock_user),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("/chat", response_model=ChatResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def chat(
    request: Request,
    body: ChatRequest,
    # current_user: User = Depends(get_current_user),
):
    """Non-streaming chat (for clients that don't support SSE)."""
    session_id = body.session_id or str(uuid.uuid4())
    # Mock user for local testing
    from app.models.user import User
    mock_user = User(id=1, email="guest@example.com", name="Guest")
    
    full_response = ""
    intent = "unknown"
    sources = []
    tool_outputs = []
    token_usage = {}

    async for event in _stream_response(body, session_id, mock_user):
        line = event.replace("data: ", "").strip()
        if not line:
            continue
        try:
            data = json.loads(line)
            if data["type"] == "token":
                full_response += data["content"]
            elif data["type"] == "done":
                intent = data.get("intent", "unknown")
                sources = data.get("sources", [])
                tool_outputs = data.get("tool_outputs", [])
                token_usage = data.get("token_usage", {})
        except json.JSONDecodeError:
            pass

    return ChatResponse(
        session_id=session_id,
        message=full_response,
        intent=intent,
        sources=sources,
        tool_outputs=tool_outputs,
        token_usage=token_usage,
    )


@router.get("/chat/history/{session_id}")
async def get_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve conversation history for a session."""
    mem = EpisodicMemory(user_id=str(current_user.id), session_id=session_id)
    history = await mem.get_history()
    return {"session_id": session_id, "messages": history}


# ── Streaming generator ────────────────────────────────────────────────────────

async def _stream_response(
    body: ChatRequest,
    session_id: str,
    current_user: User,
) -> AsyncGenerator[str, None]:
    try:
        # Load conversation history
        mem = EpisodicMemory(user_id=str(current_user.id), session_id=session_id)
        history_msgs = await mem.get_langchain_messages()

        # Build initial state
        state: AgentState = {
            "messages": history_msgs + [HumanMessage(content=body.message)],
            "user_id": str(current_user.id),
            "session_id": session_id,
            "intent": None,
            "retrieved_context": [],
            "user_profile": {},
            "tool_outputs": [],
            "final_response": "",
            "metadata": {
                "document_id": body.document_id,
            },
        }

        # Get compiled graph
        graph = await get_compiled_graph()

        # Run the graph
        config = {"configurable": {"thread_id": session_id}}
        result = await graph.ainvoke(state, config=config)

        # Stream the final response token by token (simulated — 
        # for true streaming, wire Anthropic streaming API into the agent nodes)
        response_text = result.get("final_response", "")
        words = response_text.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
            await asyncio.sleep(0.01)  # ~100 tokens/sec simulated pace

        # Final metadata event
        sources = [
            {
                "text": c["text"][:200],
                "source": c.get("metadata", {}).get("source", ""),
                "score": c.get("rerank_score", 0),
            }
            for c in result.get("retrieved_context", [])[:3]
        ]
        yield f"data: {json.dumps({'type': 'done', 'session_id': session_id, 'intent': result.get('intent', 'unknown'), 'sources': sources, 'tool_outputs': result.get('tool_outputs', []), 'token_usage': result.get('metadata', {}).get('token_usage', {})})}\n\n"

    except Exception as exc:
        logger.exception("Chat stream error: %s", exc)
        yield f"data: {json.dumps({'type': 'error', 'message': 'An error occurred. Please try again.'})}\n\n"
