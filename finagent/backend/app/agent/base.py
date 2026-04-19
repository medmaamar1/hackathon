"""
app/agent/base.py

Base class for all 3 sub-agents.
Implements the ReAct loop: Reason → Act (tool calls) → Observe → Synthesize.

Based on:
- ReAct (Yao et al., 2023): interleaved reasoning + action traces
- Tool calling via Anthropic native tool use API
- RAG-grounded responses to prevent hallucination
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langfuse import Langfuse

from app.config import get_settings
from app.rag.retriever import get_retriever
from app.tools.calculator import FinancialCalculator
from app.tools.pdf_parser import PDFParser

logger = logging.getLogger(__name__)
settings = get_settings()


class BaseFinAgent(ABC):
    """
    All 3 sub-agents (Explain, Plan, Wealth) inherit from this.
    
    Each run() call:
    1. Retrieves relevant context from ChromaDB (RAG)
    2. Builds a grounded system prompt
    3. Runs the ReAct tool-use loop (max 5 iterations)
    4. Returns final response + metadata
    """

    MAX_ITERATIONS = 5

    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.primary_model,
            google_api_key=settings.google_api_key,
            temperature=0,
            convert_system_message_to_human=True, # Safety for some Gemini versions
        )
        self.calculator = FinancialCalculator()
        self.pdf_parser = PDFParser()
        self.langfuse = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        ) if settings.langfuse_public_key else None

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Override in each sub-agent with domain-specific instructions."""
        ...

    @property
    @abstractmethod
    def tools_spec(self) -> list[dict]:
        """Anthropic tool definitions available to this sub-agent."""
        ...

    @abstractmethod
    async def handle_tool_call(self, tool_name: str, tool_input: dict) -> str:
        """Execute a tool and return the string result."""
        ...

    async def run(self, state: dict) -> dict:
        """
        Main entry point called by the LangGraph node using Gemini 1.5 Flash.
        """
        session_id = state.get("session_id", "")
        user_id = state.get("user_id", "")

        # ── 1. Retrieve context ───────────────────────────────────────────────
        last_user_msg = self._get_last_user_message(state)
        retriever = await get_retriever()
        chunks = await retriever.retrieve(last_user_msg, k=5)
        context_text = self._format_context(chunks)

        # ── 2. Build local copy of history for LLM loop ─────────────────────
        # Convert state messages to LangChain format
        messages = [SystemMessage(content=self._build_system(context_text, state.get("user_profile", {})))]
        for msg in state.get("messages", []):
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))

        # ── 3. ReAct loop ─────────────────────────────────────────────────────
        trace = None
        if self.langfuse:
            trace = self.langfuse.trace(
                name=f"{self.__class__.__name__}",
                user_id=user_id,
                session_id=session_id,
                metadata={"intent": state.get("intent")},
            )

        all_tool_outputs = []
        final_text = ""
        
        # Bind tools to Gemini LLM
        llm_with_tools = self.llm.bind_tools(self.tools_spec)

        for iteration in range(self.MAX_ITERATIONS):
            response = await llm_with_tools.ainvoke(messages)
            
            # Append AI turn to history
            messages.append(response)

            # Check if Gemini wants to call tools
            if not response.tool_calls:
                final_text = response.content
                break

            # Execute tool calls
            for tool_call in response.tool_calls:
                name = tool_call["name"]
                args = tool_call["args"]
                
                logger.info("session=%s iter=%d tool=%s", session_id, iteration, name)
                result = await self.handle_tool_call(name, args)
                
                all_tool_outputs.append({
                    "tool": name,
                    "input": args,
                    "output": result,
                })
                
                # Add tool response to history
                messages.append(ToolMessage(
                    tool_call_id=tool_call["id"],
                    content=str(result)
                ))

        if trace:
            trace.update(
                output=final_text,
                metadata={
                    "iterations": iteration + 1,
                    "tools_used": [t["tool"] for t in all_tool_outputs],
                },
            )

        return {
            "final_response": final_text,
            "retrieved_context": chunks,
            "tool_outputs": all_tool_outputs,
            "metadata": {
                "iterations": iteration + 1,
                "agent": self.__class__.__name__,
            },
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_last_user_message(self, state: dict) -> str:
        from langchain_core.messages import HumanMessage
        for msg in reversed(state.get("messages", [])):
            if isinstance(msg, HumanMessage):
                return str(msg.content)
        return ""

    def _format_context(self, chunks: list[dict]) -> str:
        if not chunks:
            return "No specific documents retrieved."
        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("metadata", {}).get("source", "unknown")
            parts.append(f"[{i}] Source: {source}\n{chunk['text']}")
        return "\n\n".join(parts)

    def _build_system(self, context: str, user_profile: dict) -> str:
        profile_str = ""
        if user_profile:
            items = [f"  - {k}: {v}" for k, v in user_profile.items() if v]
            if items:
                profile_str = "\n\nUser profile (from past conversations):\n" + "\n".join(items)

        return (
            f"{self.system_prompt}"
            f"{profile_str}"
            f"\n\n---\nRelevant knowledge base context:\n{context}\n---"
            "\n\nIMPORTANT RULES:"
            "\n- Ground every claim in the retrieved context when possible."
            "\n- If uncertain, say so — never hallucinate financial figures."
            "\n- Cite sources as [1], [2] etc. when referencing retrieved content."
            "\n- Use plain language; avoid unexplained jargon."
            "\n- If the user uploaded a document, refer to it by name."
        )

    def _build_messages(self, state: dict) -> list[dict]:
        """Convert LangGraph messages to Anthropic API format."""
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        result = []
        for msg in state.get("messages", []):
            if isinstance(msg, HumanMessage):
                result.append({"role": "user", "content": str(msg.content)})
            elif isinstance(msg, AIMessage):
                result.append({"role": "assistant", "content": str(msg.content)})
            # Skip SystemMessage — we pass system separately
        # Anthropic requires alternating roles starting with user
        if not result or result[0]["role"] != "user":
            result = [{"role": "user", "content": "Hello"}] + result
        return result
