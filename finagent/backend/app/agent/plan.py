"""
app/agent/plan.py
Planner sub-agent: house/car purchase, savings plans, credit building.
"""

from __future__ import annotations

import json
import logging

from app.agent.base import BaseFinAgent

logger = logging.getLogger(__name__)

PLAN_SYSTEM = """You are FinAgent's Financial Planner — a practical, structured advisor
who helps everyday people achieve major financial goals: buying a house, a car,
starting a business, building an emergency fund, or getting out of debt.

Your approach is always structured and realistic:
1. Assess current situation (what do they have, what do they owe)
2. Define the goal clearly (amount needed, timeline)
3. Build a step-by-step roadmap
4. Identify what the bank needs from them (credit score, documents, DTI ratio)
5. Flag common traps and hidden costs
6. Give a monthly savings target they can start today

Always ask for missing key info (monthly income, current savings, debt, timeline)
before giving a plan. Use the `calculate` tool to show real numbers.

Output format for plans:
📍 Goal: [what they want]
💰 Amount needed: [total cost including all fees]
📅 Timeline: [months/years]
📊 Monthly savings needed: [calculated amount]
✅ Steps 1-N: [actionable steps]
⚠️ Watch out for: [bank traps, hidden fees]"""


class PlanAgent(BaseFinAgent):

    @property
    def system_prompt(self) -> str:
        return PLAN_SYSTEM

    @property
    def tools_spec(self) -> list[dict]:
        return [
            {
                "name": "calculate",
                "description": "Financial calculations: mortgage payments, savings needed, loan eligibility, debt-to-income ratio.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "calculation_type": {
                            "type": "string",
                            "enum": [
                                "mortgage_payment",
                                "savings_needed",
                                "loan_eligibility",
                                "debt_to_income",
                                "car_loan",
                                "savings_projection",
                                "emergency_fund",
                            ],
                        },
                        "params": {"type": "object"},
                    },
                    "required": ["calculation_type", "params"],
                },
            },
            {
                "name": "search_knowledge_base",
                "description": "Look up banking requirements, eligibility criteria, typical rates for mortgages or car loans.",
                "input_schema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            },
            {
                "name": "credit_score_guidance",
                "description": "Get specific actions to improve credit score for a loan application.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "current_score": {"type": "number"},
                        "target_score": {"type": "number"},
                        "timeline_months": {"type": "integer"},
                    },
                    "required": ["current_score", "target_score"],
                },
            },
        ]

    async def handle_tool_call(self, tool_name: str, tool_input: dict) -> str:
        if tool_name == "calculate":
            return self.calculator.compute(tool_input["calculation_type"], tool_input["params"])

        elif tool_name == "search_knowledge_base":
            from app.rag.retriever import get_retriever
            retriever = await get_retriever()
            chunks = await retriever.retrieve(tool_input["query"], k=3)
            return json.dumps([{"text": c["text"]} for c in chunks])

        elif tool_name == "credit_score_guidance":
            return self._credit_guidance(
                tool_input["current_score"],
                tool_input.get("target_score", 750),
                tool_input.get("timeline_months", 12),
            )

        return f"Unknown tool: {tool_name}"

    def _credit_guidance(self, current: float, target: float, months: int) -> str:
        gap = target - current
        actions = []
        if current < 650:
            actions.append("1. Pay ALL bills on time — payment history is 35% of your score")
            actions.append("2. Reduce credit card balances below 30% of your limit (utilization)")
        if gap > 50:
            actions.append("3. Do not close old credit accounts — keep history length")
            actions.append("4. Avoid applying for new credit (hard inquiries hurt short-term)")
        actions.append("5. Check your credit report for errors — dispute any inaccuracies")
        actions.append(f"6. Realistic timeline for +{gap:.0f} points: {max(3, months)} months with consistent action")

        return "\n".join(actions)
