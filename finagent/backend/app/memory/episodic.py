"""
app/memory/episodic.py

Short-term / session memory: stores conversation turns per user per session.
Backed by PostgreSQL via SQLModel.

Based on:
- A-MEM (2025): Zettelkasten-inspired memory with retroactive attribute updates
- MemoryBank (AAAI 2024): long-term memory enhancement for LLMs
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from sqlmodel import Field, SQLModel, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import get_db_context

logger = logging.getLogger(__name__)


class ConversationTurn(SQLModel, table=True):
    __tablename__ = "conversation_turns"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    session_id: str = Field(index=True)
    role: str                    # "user" | "assistant"
    content: str
    intent: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EpisodicMemory:
    """
    Per-session episodic memory.
    Loads/saves conversation turns to PostgreSQL.
    """

    def __init__(self, user_id: str, session_id: str):
        self.user_id = user_id
        self.session_id = session_id

    async def get_history(self, limit: int = 20) -> list[dict]:
        """Return last N turns as plain dicts."""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConversationTurn)
                .where(
                    ConversationTurn.user_id == self.user_id,
                    ConversationTurn.session_id == self.session_id,
                )
                .order_by(ConversationTurn.created_at)
                .limit(limit)
            )
            turns = result.scalars().all()
        return [
            {
                "role": t.role,
                "content": t.content,
                "intent": t.intent,
                "created_at": t.created_at.isoformat(),
            }
            for t in turns
        ]

    async def get_langchain_messages(self, limit: int = 10) -> list[BaseMessage]:
        """Return history as LangChain message objects for the agent graph."""
        history = await self.get_history(limit=limit)
        messages: list[BaseMessage] = []
        for turn in history:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            else:
                messages.append(AIMessage(content=turn["content"]))
        return messages

    async def save_turn(
        self,
        user_message: str,
        assistant_message: str,
        intent: str = "unknown",
    ) -> None:
        async with get_db_context() as db:
            db.add(ConversationTurn(
                user_id=self.user_id,
                session_id=self.session_id,
                role="user",
                content=user_message,
                intent=intent,
            ))
            db.add(ConversationTurn(
                user_id=self.user_id,
                session_id=self.session_id,
                role="assistant",
                content=assistant_message,
                intent=intent,
            ))
            await db.commit()
