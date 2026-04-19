"""
app/agent/graph.py

The FinAgent LangGraph state machine.

Architecture inspired by:
- ReAct pattern (Yao et al., 2023): Reason → Act → Observe loop
- FinCon multi-agent system (2024): specialized sub-agents per domain
- AAPM (2024): long-term memory + RAG iterative feedback loop

Graph flow:
  START
    │
    ▼
  [route]          ← classify intent with fast model
    │
    ├──► [explain]  ← Educator sub-agent
    ├──► [plan]     ← Planner sub-agent
    └──► [wealth]   ← Wealth advisor sub-agent
           │
           ▼
        [respond]   ← synthesize + stream
           │
           ▼
          END
"""

from __future__ import annotations

import logging
from typing import Annotated, Any, Literal

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

from app.agent.explain import ExplainAgent
from app.agent.plan import PlanAgent
from app.agent.router import IntentRouter
from app.agent.wealth import WealthAgent
from app.config import get_settings
from app.memory.episodic import EpisodicMemory
from app.memory.semantic import SemanticMemory

logger = logging.getLogger(__name__)
settings = get_settings()


# ── Agent State ───────────────────────────────────────────────────────────────
class AgentState(TypedDict):
    """
    Shared state flowing through every node.
    `messages` uses LangGraph's add_messages reducer (append-only).
    """
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    session_id: str
    intent: Literal["explain", "plan", "wealth", "unknown"] | None
    retrieved_context: list[dict[str, Any]]   # RAG chunks
    user_profile: dict[str, Any]              # from semantic memory
    tool_outputs: list[dict[str, Any]]
    final_response: str
    metadata: dict[str, Any]                  # tracing, token counts, etc.


# ── Node functions ────────────────────────────────────────────────────────────

async def route_node(state: AgentState, config: RunnableConfig) -> dict:
    """
    Classify the user's intent into one of 3 pillars using the fast model.
    Also loads user profile from semantic memory.
    """
    router = IntentRouter()
    last_human = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)),
        None,
    )
    if not last_human:
        return {"intent": "unknown"}

    intent = await router.classify(str(last_human.content))

    # Load user's long-term profile (goals, past topics, financial context)
    mem = SemanticMemory(user_id=state["user_id"])
    profile = await mem.get_profile()

    logger.info("session=%s intent=%s", state["session_id"], intent)
    return {"intent": intent, "user_profile": profile}


async def explain_node(state: AgentState, config: RunnableConfig) -> dict:
    """Educator sub-agent: decode documents, explain banking terms."""
    agent = ExplainAgent()
    result = await agent.run(state)
    return result


async def plan_node(state: AgentState, config: RunnableConfig) -> dict:
    """Planner sub-agent: house/car purchase, savings, credit guidance."""
    agent = PlanAgent()
    result = await agent.run(state)
    return result


async def wealth_node(state: AgentState, config: RunnableConfig) -> dict:
    """Wealth advisor sub-agent: strategies, compound interest, leverage."""
    agent = WealthAgent()
    result = await agent.run(state)
    return result


async def respond_node(state: AgentState, config: RunnableConfig) -> dict:
    """
    Final synthesis node.
    Saves assistant turn to episodic memory and updates user profile.
    """
    response = state.get("final_response", "")

    # Persist episodic memory
    mem = EpisodicMemory(
        user_id=state["user_id"],
        session_id=state["session_id"],
    )
    await mem.save_turn(
        user_message=str(state["messages"][-2].content) if len(state["messages"]) >= 2 else "",
        assistant_message=response,
        intent=state.get("intent", "unknown"),
    )

    # Update semantic memory with any new facts learned
    sem = SemanticMemory(user_id=state["user_id"])
    await sem.update_from_conversation(
        user_profile=state.get("user_profile", {}),
        latest_turn=response,
    )

    return {
        "messages": [AIMessage(content=response)],
        "final_response": response,
    }


# ── Routing logic ─────────────────────────────────────────────────────────────

def route_to_pillar(state: AgentState) -> str:
    intent = state.get("intent", "unknown")
    mapping = {
        "explain": "explain",
        "plan": "plan",
        "wealth": "wealth",
    }
    return mapping.get(intent, "explain")  # default to explain for unknown


# ── Graph assembly ────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("route", route_node)
    graph.add_node("explain", explain_node)
    graph.add_node("plan", plan_node)
    graph.add_node("wealth", wealth_node)
    graph.add_node("respond", respond_node)

    # Entry point
    graph.add_edge(START, "route")

    # Conditional routing based on intent
    graph.add_conditional_edges(
        "route",
        route_to_pillar,
        {
            "explain": "explain",
            "plan": "plan",
            "wealth": "wealth",
        },
    )

    # All pillars feed into respond
    graph.add_edge("explain", "respond")
    graph.add_edge("plan", "respond")
    graph.add_edge("wealth", "respond")
    graph.add_edge("respond", END)

    return graph


async def get_compiled_graph(checkpointer=None):
    """
    Returns the compiled, executable graph.
    In production, pass an AsyncPostgresSaver checkpointer for persistence.
    """
    graph = build_graph()
    if checkpointer:
        return graph.compile(checkpointer=checkpointer)
    return graph.compile()
