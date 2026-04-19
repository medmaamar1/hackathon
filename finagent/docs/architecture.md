# FinAgent Architecture Deep-Dive

## Research Foundation

This agent is built on peer-reviewed research, not guesswork:

### 1. ReAct Pattern (Yao et al., 2023)
> *"Synergizing Reasoning and Acting in Language Models"*

Every sub-agent uses the ReAct loop: **Reason → Act → Observe → Reason...**
The agent doesn't just generate text — it thinks about what tools to call, calls them,
reads the output, then reasons again. This is what separates a production agent from
a chatbot.

**Implementation:** `app/agent/base.py` — the `run()` method with the `for iteration in range(MAX_ITERATIONS)` loop.

### 2. FinCon Multi-Agent Architecture (2024)
> *"A Synthesized LLM Multi-Agent System with Conceptual Verbal Reinforcement"*

Instead of one monolithic agent, we use specialized sub-agents per domain:
- `ExplainAgent` — banking educator
- `PlanAgent` — financial planner  
- `WealthAgent` — wealth strategist

Each has its own system prompt, tools, and expertise. The `IntentRouter` dispatches to the right one.

**Implementation:** `app/agent/graph.py` — LangGraph state machine with conditional routing.

### 3. MemoRAG (Qian et al., 2025)
> *"Boosting Long Context Processing with Global Memory-Enhanced Retrieval Augmentation"*

Pure vector search misses context. We use **hybrid retrieval**:
- Dense (semantic): ChromaDB + sentence-transformers cosine similarity
- Sparse (keyword): BM25Okapi for exact term matching
- Fusion: Reciprocal Rank Fusion (RRF) combines both lists
- Reranking: Cross-encoder re-scores top candidates for maximum relevance

**Implementation:** `app/rag/retriever.py` — `HybridRetriever.retrieve()`

### 4. A-MEM (Xu et al., 2025, NeurIPS)
> *"Agentic Memory for LLM Agents via Zettelkasten principles"*

Two-layer memory system:
- **Episodic memory**: per-session turn history (PostgreSQL)
- **Semantic memory**: persistent user profile extracted across all sessions (PostgreSQL JSON)

On every response, the agent extracts new facts about the user (income, goals, situation)
and stores them. Future conversations start with this context already loaded.

**Implementation:** `app/memory/episodic.py` + `app/memory/semantic.py`

### 5. Context Engineering (ZenML 2025, 1200-deployment study)
> Key finding: teams that ship reliable LLM systems focus on *context engineering* —
> architecting what information flows into the model, not just prompting.

Applied in FinAgent:
- RAG context is formatted with source citations [1], [2]
- User profile is injected into every system prompt
- Tool outputs are structured JSON that agents can parse reliably
- System prompts have explicit output format requirements

---

## Data Flow (Request Lifecycle)

```
1. User sends message via React → POST /api/v1/chat/stream
2. JWT auth middleware validates token
3. Rate limiter checks per-IP limit (30 req/min)
4. EpisodicMemory loads last 10 conversation turns
5. AgentState initialized with messages + user_id + session_id
6. LangGraph graph.ainvoke(state):
   a. route_node: IntentRouter classifies → "explain" | "plan" | "wealth"
   b. SemanticMemory.get_profile() loads user's persistent facts
   c. Sub-agent node runs:
      i.   HybridRetriever retrieves top-5 relevant chunks
      ii.  System prompt built with context + user profile
      iii. ReAct loop: Anthropic API → tool calls → observe → repeat
   d. respond_node:
      i.   Saves turn to EpisodicMemory (PostgreSQL)
      ii.  SemanticMemory.update_from_conversation() extracts new facts
7. Response streamed as SSE tokens → React updates bubble in real-time
8. Langfuse trace recorded with token counts, tool calls, latency
9. Prometheus metrics updated (request count, latency histogram)
```

---

## Why These Technology Choices

| Choice | Why |
|---|---|
| **Anthropic Claude** | Best tool use, long context, instruction following for finance |
| **LangGraph** | Stateful graph > linear chains; native checkpointing; human-in-loop ready |
| **ChromaDB** | Simple, self-hosted, no vendor lock-in; swap for Pinecone/Weaviate in prod |
| **BM25 + dense hybrid** | BM25 catches exact banking terms ("DTI", "EURIBOR"); dense catches semantics |
| **Cross-encoder reranking** | Prevents RAG from surfacing plausible-but-wrong chunks |
| **PostgreSQL** | ACID transactions for user data; pgvector available if you migrate later |
| **FastAPI + SSE** | Async throughout; SSE simpler than WebSocket for one-way streaming |
| **RS256 JWT** | Asymmetric signing; public key can be distributed to microservices |

---

## Scaling Path

**Stage 1 (0-1000 users):** Single Docker Compose as shipped
**Stage 2 (1k-10k users):**
- PostgreSQL → managed RDS
- ChromaDB → Pinecone or Weaviate cloud
- Add Redis semantic cache (cut LLM costs 30-40%)
- 2 Gunicorn workers → horizontal pod autoscaling on K8s

**Stage 3 (10k+ users):**
- Dedicated embedding service (GPU instance)
- Fine-tune a smaller model on your banking domain Q&A logs
- A/B test prompts using Langfuse experiments
- Add human-in-the-loop for high-stakes advice (LangGraph interrupt nodes)

---

## Adding a New Pillar

1. Create `app/agent/my_pillar.py` extending `BaseFinAgent`
2. Define `system_prompt`, `tools_spec`, `handle_tool_call`
3. Add node in `app/agent/graph.py`: `graph.add_node("my_pillar", my_pillar_node)`
4. Update `IntentRouter` classifier keywords + LLM prompt
5. Add test cases in `evals/eval_agent.py`
6. Add quick prompts in `frontend/src/App.tsx`

---

## Security Considerations

- Never log raw user messages (PII) — only session IDs
- All file uploads: content-type validated, size-limited (10MB), stored temporarily
- JWT RS256: private key never leaves backend; rotate every 90 days
- Rate limiting: 30 req/min per IP (adjust for authenticated users)
- ChromaDB: bind to localhost only; not exposed externally
- ANTHROPIC_API_KEY: env-only, never in source, never in logs
- Financial disclaimer shown on every response
