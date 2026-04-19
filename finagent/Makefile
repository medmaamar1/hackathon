.PHONY: help dev infra migrate seed test eval lint build keys

help:
	@echo ""
	@echo "FinAgent — Development Commands"
	@echo "================================"
	@echo "make infra     Start Postgres, Redis, ChromaDB via Docker"
	@echo "make migrate   Run Alembic migrations"
	@echo "make seed      Load knowledge base into ChromaDB"
	@echo "make keys      Generate RSA JWT keys"
	@echo "make dev       Start backend (FastAPI) in dev mode"
	@echo "make frontend  Start React frontend"
	@echo "make test      Run pytest suite"
	@echo "make eval      Run LLM quality eval harness"
	@echo "make lint      Run ruff linter"
	@echo "make build     Build Docker images"
	@echo ""

infra:
	docker compose -f docker/docker-compose.yml up postgres redis chroma -d
	@echo "✅ Infrastructure running"

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python scripts/seed_knowledge.py

keys:
	mkdir -p backend/keys
	openssl genrsa -out backend/keys/private.pem 2048
	openssl rsa -in backend/keys/private.pem -pubout -out backend/keys/public.pem
	@echo "✅ JWT keys generated in backend/keys/"

dev:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	cd backend && pytest tests/ -v --asyncio-mode=auto

eval:
	cd backend && python evals/eval_agent.py

lint:
	cd backend && ruff check app/ && ruff format --check app/

build:
	docker compose -f docker/docker-compose.yml build

up:
	docker compose -f docker/docker-compose.yml up

monitoring:
	docker compose -f docker/docker-compose.yml --profile monitoring up -d
