"""
tests/test_agent.py

Integration tests for the FinAgent system.
Tests: router, sub-agents, calculator, memory, API endpoints.
"""

from __future__ import annotations

import json
import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.main import app
from app.agent.router import IntentRouter
from app.tools.calculator import FinancialCalculator


# ── Router tests ───────────────────────────────────────────────────────────────

class TestIntentRouter:
    @pytest.mark.asyncio
    async def test_keyword_plan_house(self):
        router = IntentRouter()
        intent = await router.classify("I want to buy a house in 2 years")
        assert intent == "plan"

    @pytest.mark.asyncio
    async def test_keyword_wealth_compound(self):
        router = IntentRouter()
        intent = await router.classify("explain compound interest tricks")
        assert intent == "wealth"

    @pytest.mark.asyncio
    async def test_explain_apr(self):
        router = IntentRouter()
        # APR explanation — no keyword hit, goes to LLM
        intent = await router.classify("what is APR on my loan document?")
        assert intent in ("explain", "plan", "wealth")  # LLM call — just check it runs

    @pytest.mark.asyncio
    async def test_car_loan_classify(self):
        router = IntentRouter()
        intent = await router.classify("how much car can I afford?")
        assert intent == "plan"


# ── Calculator tests ──────────────────────────────────────────────────────────

class TestFinancialCalculator:
    def setup_method(self):
        self.calc = FinancialCalculator()

    def test_monthly_payment_basic(self):
        result = json.loads(self.calc.compute("monthly_payment", {
            "principal": 200000,
            "annual_rate": 0.05,
            "years": 25,
        }))
        # 25yr, 5%, €200k → ~€1169/mo
        assert 1100 < result["monthly_payment"] < 1250
        assert result["total_interest"] > 0

    def test_zero_interest_loan(self):
        result = json.loads(self.calc.compute("monthly_payment", {
            "principal": 12000,
            "annual_rate": 0.0,
            "years": 1,
        }))
        assert result["monthly_payment"] == pytest.approx(1000, abs=1)

    def test_compound_interest(self):
        result = json.loads(self.calc.compute("compound_interest", {
            "principal": 10000,
            "annual_rate": 0.05,
            "years": 10,
            "compounding": "monthly",
        }))
        assert result["future_value"] > 16000   # 5% for 10yr should beat 16k
        assert result["interest_earned"] > 0
        assert result["years_to_double"] == pytest.approx(14.4, abs=0.5)

    def test_savings_needed(self):
        result = json.loads(self.calc.compute("savings_needed", {
            "goal": 50000,
            "years": 5,
            "annual_rate": 0.04,
        }))
        assert result["monthly_savings_needed"] > 0
        assert result["monthly_savings_needed"] < 1000  # sanity

    def test_rule_of_72(self):
        result = json.loads(self.calc.compute("rule_of_72", {"annual_rate": 0.06}))
        assert result["years_to_double"] == pytest.approx(12.0, abs=0.1)

    def test_dti_ratio(self):
        result = json.loads(self.calc.compute("debt_to_income", {
            "monthly_debt_payments": 900,
            "gross_monthly_income": 3000,
        }))
        assert result["dti_ratio_percent"] == pytest.approx(30.0, abs=0.1)

    def test_offset_mortgage(self):
        result = json.loads(self.calc.compute("offset_mortgage", {
            "mortgage_balance": 200000,
            "mortgage_rate": 0.04,
            "offset_savings": 50000,
            "years_remaining": 20,
        }))
        assert result["annual_interest_saved"] > 0
        assert result["total_interest_saved_over_term"] > 0

    def test_cd_ladder(self):
        result = json.loads(self.calc.compute("cd_ladder", {
            "total_amount": 25000,
            "num_rungs": 5,
        }))
        assert len(result["ladder"]) == 5
        assert result["total_interest_earned"] > 0
        # Each rung should be equal
        for rung in result["ladder"]:
            assert rung["amount"] == pytest.approx(5000, abs=1)

    def test_loan_eligibility(self):
        result = json.loads(self.calc.compute("loan_eligibility", {
            "gross_monthly_income": 4000,
            "existing_monthly_debt": 200,
            "annual_rate": 0.055,
            "years": 25,
        }))
        assert result["max_loan_amount"] > 100000  # should qualify for something

    def test_unknown_calculation(self):
        result = json.loads(self.calc.compute("nonexistent_calc", {}))
        assert "error" in result


# ── API endpoint tests ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(app=app, base_url="http://test") as client:
        r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login():
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register
        r = await client.post("/api/v1/auth/register", json={
            "name": "Test User",
            "email": "test@finagent.io",
            "password": "testpassword123",
        })
        assert r.status_code in (201, 409)  # 409 if already exists

        # Login
        r = await client.post("/api/v1/auth/login", json={
            "email": "test@finagent.io",
            "password": "testpassword123",
        })
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert "refresh_token" in data


@pytest.mark.asyncio
async def test_chat_requires_auth():
    async with AsyncClient(app=app, base_url="http://test") as client:
        r = await client.post("/api/v1/chat", json={"message": "Hello"})
    assert r.status_code == 403


# ── pytest config ──────────────────────────────────────────────────────────────

# conftest.py (inline)
@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
