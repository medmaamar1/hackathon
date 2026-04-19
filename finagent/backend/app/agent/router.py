"""
app/agent/router.py

Intent classification using the fast (haiku) model.
Classifies every user message into: explain | plan | wealth | unknown

Uses structured output (JSON mode) for deterministic classification.
Falls back to keyword heuristics if LLM call fails.
"""

from __future__ import annotations

import json
import logging
import re

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

ROUTER_SYSTEM_PROMPT = """You are an intent classifier for a banking AI agent.
Classify the user message into EXACTLY ONE of these categories:

- "explain": User wants to understand a bank document, term, fee, clause, contract,
  interest rate explanation, what something means, decode confusing text, understand
  their statement, or ask "what is X" about banking.

- "plan": User is planning a major purchase (house, car, business), wants to know
  how to save, manage their budget, improve credit score, calculate loan repayments,
  create a financial roadmap, or asks "how do I afford / prepare for X".

- "wealth": User wants to learn strategies the wealthy use: compound interest tricks,
  high-yield accounts, leverage, debt as a tool, offset accounts, tax efficiency,
  passive income from banking products, making money work harder.

- "unknown": Cannot determine intent from the message.

Respond ONLY with valid JSON in this exact format:
{"intent": "explain", "confidence": 0.95, "reasoning": "user asked about APR meaning"}
No other text. No markdown."""


class IntentRouter:
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.fast_model,
            google_api_key=settings.google_api_key,
            temperature=0,
        )

    async def classify(self, user_message: str) -> str:
        """
        Returns one of: explain | plan | wealth | unknown
        """
        # ── Keyword fast-path (no LLM cost for obvious cases) ─────────────────
        fast = self._keyword_heuristic(user_message)
        if fast:
            logger.debug("Router fast-path: %s", fast)
            return fast

        # ── LLM classification ────────────────────────────────────────────────
        try:
            messages = [
                SystemMessage(content=ROUTER_SYSTEM_PROMPT),
                HumanMessage(content=user_message[:500])
            ]
            response = await self.llm.ainvoke(messages)
            raw = response.content.strip()
            # Clean possible markdown JSON blocks
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].strip()
            
            parsed = json.loads(raw)
            intent = parsed.get("intent", "explain")
            logger.info(
                "Router classified '%s...' → %s",
                user_message[:40],
                intent,
            )
            return intent if intent in ("explain", "plan", "wealth") else "explain"

        except Exception as exc:
            logger.warning("Router LLM failed (%s), falling back to explain", exc)
            return "explain"

    @staticmethod
    def _keyword_heuristic(text: str) -> str | None:
        """
        Zero-cost classification for high-confidence patterns.
        Returns None if uncertain (triggers LLM call).
        """
        t = text.lower()

        plan_keywords = [
            r"\bbuy\s+(a\s+)?(house|home|car|vehicle|property)\b",
            r"\bhow\s+(much|to)\s+save\b",
            r"\bmortgage\s+plan\b",
            r"\bloan\s+repayment\b",
            r"\bdown\s+payment\b",
            r"\bcredit\s+score\b",
            r"\bfinancial\s+plan\b",
        ]
        wealth_keywords = [
            r"\bcompound\s+interest\b",
            r"\bhigh.yield\b",
            r"\boffset\s+account\b",
            r"\bleverage\b",
            r"\bmake\s+money\s+(work|grow)\b",
            r"\bpassive\s+income\b",
            r"\bwealth\s+(trick|secret|strategy)\b",
            r"\brich\s+people\b",
        ]

        for pattern in plan_keywords:
            if re.search(pattern, t):
                return "plan"
        for pattern in wealth_keywords:
            if re.search(pattern, t):
                return "wealth"
        return None
