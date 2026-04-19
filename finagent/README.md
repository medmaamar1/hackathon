# FinAgent — Production Banking AI Agent

A production-grade conversational AI agent for banking customers built on:
- **ReAct pattern** (Yao et al., 2023) — Reason → Act → Observe loop
- **RAG with hybrid search** (dense + sparse) for document grounding
- **Modular LangGraph** state machine with per-pillar sub-agents
- **FastAPI** async backend with JWT auth, rate limiting, observability
- **React + Vite** frontend with streaming SSE responses

## Architecture

```
User ──→ React Frontend ──→ FastAPI (JWT auth + rate limit)
                                     │
                          LangGraph Orchestrator
                         ┌────────────────────────┐
                         │  Router Agent           │
                         │  (classifies intent)    │
                         └───┬──────┬──────┬───────┘
                             │      │      │
                      ┌──────▼┐ ┌───▼──┐ ┌▼──────────┐
                      │Explain│ │Plan  │ │Wealth      │
                      │Agent  │ │Agent │ │Agent       │
                      └──┬────┘ └──┬───┘ └─────┬──────┘
                         │         │            │
                    ┌────▼─────────▼────────────▼────┐
                    │         Tool Layer               │
                    │  RAG · Calculator · PDFParser    │
                    │  WebSearch · ProfileMemory       │
                    └─────────────┬────────────────────┘
                                  │
                         ┌────────▼──────────┐
                         │  ChromaDB (vectors)│
                         │  PostgreSQL (state)│
                         │  Redis (cache)     │
                         └───────────────────┘
```

## Research Foundation

This agent is grounded in:
1. **ReAct** — Synergizing Reasoning and Acting in Language Models (Yao et al., 2023)
2. **FinCon** — Synthesized LLM Multi-Agent for Financial Decision Making (2024)
3. **A-MEM** — Agentic Memory for LLM Agents via Zettelkasten principles (2025)
4. **MemoRAG** — Long-context processing with global memory retrieval augmentation (2025)
5. **AAPM** — Long-term memory + RAG for iterative financial report synthesis (2024)
6. Context Engineering principles from ZenML 1200-deployment study (2025)

## The 3 Pillars

| Pillar | Sub-Agent | Core Capability |
|---|---|---|
| **Educator** | `explain_agent` | Decode bank documents, explain terms, demystify fees |
| **Planner** | `plan_agent` | House/car purchase planning, savings projections, credit guidance |
| **Wealth** | `wealth_agent` | Compound interest, leverage, offset accounts, high-yield strategies |

## Stack

| Layer | Tech |
|---|---|
| LLM | Claude claude-sonnet-4-20250514 (primary), claude-haiku-4-5 (routing/cheap tasks) |
| Orchestration | LangGraph 0.2+ stateful graph |
| RAG | ChromaDB + sentence-transformers + BM25 hybrid |
| Memory | mem0 + pgvector (per-user semantic memory) |
| Backend | FastAPI + uvicorn + Pydantic v2 |
| Auth | JWT (RS256) + refresh tokens |
| Cache | Redis (semantic cache + session) |
| DB | PostgreSQL 16 + SQLModel |
| Observability | Langfuse tracing + Prometheus + Grafana |
| Frontend | React 18 + Vite + Tailwind + Framer Motion |
| Deploy | Docker Compose → AWS ECS / Railway / Fly.io |

## Quick Start

```bash
# 1. Clone and configure
cp .env.example .env
# Fill in ANTHROPIC_API_KEY, DATABASE_URL, REDIS_URL

# 2. Start infrastructure
docker compose up postgres redis chroma -d

# 3. Run migrations
cd backend && alembic upgrade head

# 4. Seed knowledge base
python scripts/seed_knowledge.py

# 5. Start backend
uvicorn app.main:app --reload --port 8000

# 6. Start frontend
cd frontend && npm install && npm run dev
```

## Project Structure

```
finagent/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── api/
│   │   │   ├── chat.py          # /api/v1/chat  (SSE streaming)
│   │   │   ├── auth.py          # /api/v1/auth  (login, refresh)
│   │   │   ├── documents.py     # /api/v1/docs  (upload, ingest)
│   │   │   └── health.py        # /api/v1/health
│   │   ├── agent/
│   │   │   ├── graph.py         # LangGraph state machine
│   │   │   ├── router.py        # Intent classifier
│   │   │   ├── explain.py       # Educator sub-agent
│   │   │   ├── plan.py          # Planner sub-agent
│   │   │   └── wealth.py        # Wealth advisor sub-agent
│   │   ├── rag/
│   │   │   ├── ingestion.py     # Document loader + chunker
│   │   │   ├── retriever.py     # Hybrid BM25 + dense retrieval
│   │   │   └── reranker.py      # Cross-encoder reranking
│   │   ├── memory/
│   │   │   ├── episodic.py      # Per-user conversation memory
│   │   │   └── semantic.py      # Long-term semantic memory (mem0)
│   │   ├── tools/
│   │   │   ├── calculator.py    # Financial calculators
│   │   │   ├── pdf_parser.py    # Upload + parse bank docs
│   │   │   └── web_search.py    # Optional real-time rates
│   │   ├── prompts/
│   │   │   ├── router.py
│   │   │   ├── explain.py
│   │   │   ├── plan.py
│   │   │   └── wealth.py
│   │   ├── models/              # SQLModel ORM
│   │   ├── schemas/             # Pydantic request/response
│   │   └── middleware/          # Auth, logging, metrics
│   ├── alembic/                 # DB migrations
│   ├── scripts/
│   │   └── seed_knowledge.py    # Load banking knowledge base
│   ├── evals/                   # LLM evaluation harness
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── Chat.tsx
│       │   ├── MessageBubble.tsx
│       │   ├── PillarSelector.tsx
│       │   └── CalculatorWidget.tsx
│       └── pages/
│           └── App.tsx
├── docker/
│   └── docker-compose.yml
└── docs/
    └── architecture.md
```
