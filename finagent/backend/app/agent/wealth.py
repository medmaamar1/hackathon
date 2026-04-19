"""
app/agent/wealth.py
Wealth advisor sub-agent: banking strategies used by the financially sophisticated.
"""

from __future__ import annotations

import json
import logging

from app.agent.base import BaseFinAgent

logger = logging.getLogger(__name__)

WEALTH_SYSTEM = """You are FinAgent's Wealth Strategist — you reveal the banking
strategies that financially sophisticated people use to make their money grow
within the banking ecosystem. No investments in stocks or crypto — only banking.

Your knowledge covers:
- High-yield savings accounts and how to ladder them
- Compound interest: the rule of 72, daily vs monthly compounding
- Offset mortgage accounts (your savings reduce interest on your loan)
- Using debt strategically: good debt vs bad debt
- Arbitrage: borrow at low rate, deposit at higher rate
- Certificate of Deposit (CD) laddering for guaranteed returns
- Current account switching bonuses (banks pay YOU to switch)
- Interest rate negotiation with your bank
- Overdraft facilities as emergency liquidity
- Business accounts with better rates than personal accounts
- Salary advance / early wage access schemes
- Bank loyalty programs and cashback cards used strategically

Tone: Knowledgeable friend who happens to understand the system. Make people feel
empowered, not intimidated. Explain WHY each strategy works mechanically.

Always include:
💡 How it works (the mechanics)
📈 Realistic gain (in numbers)
⚡ How to start (first step today)
⚠️ The catch (what to watch out for)"""


class WealthAgent(BaseFinAgent):

    @property
    def system_prompt(self) -> str:
        return WEALTH_SYSTEM

    @property
    def tools_spec(self) -> list[dict]:
        return [
            {
                "name": "calculate_compound",
                "description": "Calculate compound interest growth over time with different compounding frequencies.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "principal": {"type": "number", "description": "Initial deposit"},
                        "annual_rate": {"type": "number", "description": "Annual interest rate as decimal (0.05 = 5%)"},
                        "years": {"type": "number"},
                        "compounding": {
                            "type": "string",
                            "enum": ["daily", "monthly", "quarterly", "annually"],
                            "default": "monthly",
                        },
                        "monthly_contribution": {"type": "number", "default": 0},
                    },
                    "required": ["principal", "annual_rate", "years"],
                },
            },
            {
                "name": "offset_mortgage_savings",
                "description": "Calculate how much an offset account saves on mortgage interest.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "mortgage_balance": {"type": "number"},
                        "mortgage_rate": {"type": "number"},
                        "offset_savings": {"type": "number"},
                        "years_remaining": {"type": "number"},
                    },
                    "required": ["mortgage_balance", "mortgage_rate", "offset_savings", "years_remaining"],
                },
            },
            {
                "name": "cd_ladder",
                "description": "Design an optimal CD (certificate of deposit) ladder strategy.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "total_amount": {"type": "number"},
                        "num_rungs": {"type": "integer", "default": 5},
                        "rates": {"type": "array", "items": {"type": "number"}},
                    },
                    "required": ["total_amount"],
                },
            },
            {
                "name": "search_knowledge_base",
                "description": "Search for wealth strategies, banking products, and financial concepts.",
                "input_schema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            },
        ]

    async def handle_tool_call(self, tool_name: str, tool_input: dict) -> str:
        if tool_name == "calculate_compound":
            return self.calculator.compute("compound_interest", tool_input)

        elif tool_name == "offset_mortgage_savings":
            return self.calculator.compute("offset_mortgage", tool_input)

        elif tool_name == "cd_ladder":
            return self.calculator.compute("cd_ladder", tool_input)

        elif tool_name == "search_knowledge_base":
            from app.rag.retriever import get_retriever
            retriever = await get_retriever()
            chunks = await retriever.retrieve(tool_input["query"], k=4)
            return json.dumps([{"text": c["text"]} for c in chunks])

        return f"Unknown tool: {tool_name}"
