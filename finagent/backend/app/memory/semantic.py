"""
app/memory/semantic.py

Long-term semantic memory: stores persistent facts about the user
across all sessions (income level, goals, property interest, etc).

Backed by PostgreSQL JSON column.
On each conversation, the agent extracts new facts and merges them.

Based on:
- MIRIX (2025): multi-component memory with access control
- Continuum Memory Architecture (2026): dynamic mutation + consolidation
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import anthropic
from sqlmodel import Field, SQLModel, select

from app.config import get_settings
from app.db import get_db_context

logger = logging.getLogger(__name__)
settings = get_settings()

EXTRACT_PROMPT = """You are a memory extractor for a banking AI agent.
Given a conversation excerpt, extract any PERSISTENT facts about the user
that would be useful in future conversations.

Focus on:
- Income level (approximate monthly/annual)
- Financial goals (buy house, car, save for retirement, etc.)
- Current debts or loans
- Credit score (if mentioned)
- Family situation (single, married, children)
- Risk tolerance (conservative, moderate, aggressive)
- Country / region (for local banking context)
- Banking frustrations or questions they keep having

Return ONLY a JSON object with flat string key-value pairs.
Keys should be snake_case. Values should be concise strings.
If nothing new is revealed, return {}.

Example:
{"monthly_income": "~3000 USD", "goal": "buy house in 2 years", "country": "Tunisia"}"""


class UserProfile(SQLModel, table=True):
    __tablename__ = "user_profiles"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(unique=True, index=True)
    profile_json: str = Field(default="{}")   # JSON string
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SemanticMemory:
    """Per-user long-term profile that persists across all sessions."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def get_profile(self) -> dict:
        async with get_db_context() as db:
            result = await db.execute(
                select(UserProfile).where(UserProfile.user_id == self.user_id)
            )
            record = result.scalar_one_or_none()
        if not record:
            return {}
        try:
            return json.loads(record.profile_json)
        except json.JSONDecodeError:
            return {}

    async def update_from_conversation(
        self,
        user_profile: dict,
        latest_turn: str,
    ) -> None:
        """
        Extract new facts from the latest assistant response + existing profile,
        then merge into the stored profile.
        """
        try:
            response = await self.client.messages.create(
                model=settings.fast_model,
                max_tokens=300,
                system=EXTRACT_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": f"Existing profile: {json.dumps(user_profile)}\n\nLatest conversation excerpt:\n{latest_turn[:800]}",
                    }
                ],
            )
            raw = response.content[0].text.strip()
            # Strip markdown fences if present
            raw = raw.strip("```json").strip("```").strip()
            new_facts = json.loads(raw)

            if new_facts:
                merged = {**user_profile, **new_facts}
                await self._save_profile(merged)
                logger.debug("Updated semantic memory for user=%s: %s", self.user_id, new_facts)

        except Exception as exc:
            logger.warning("Semantic memory update failed: %s", exc)

    async def _save_profile(self, profile: dict) -> None:
        async with get_db_context() as db:
            result = await db.execute(
                select(UserProfile).where(UserProfile.user_id == self.user_id)
            )
            record = result.scalar_one_or_none()
            if record:
                record.profile_json = json.dumps(profile)
                record.updated_at = datetime.now(timezone.utc)
            else:
                db.add(UserProfile(
                    user_id=self.user_id,
                    profile_json=json.dumps(profile),
                ))
            await db.commit()
