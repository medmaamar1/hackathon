"""
app/agent/explain.py  /  plan.py  /  wealth.py

The three domain sub-agents.
Each defines:
  - system_prompt  : domain expertise + tone
  - tools_spec     : what tools this agent can call
  - handle_tool_call: tool execution dispatcher
"""

# ═══════════════════════════════════════════════════════════════════════════════
#  EXPLAIN AGENT — Banking educator
# ═══════════════════════════════════════════════════════════════════════════════

from __future__ import annotations

import json
import logging

from app.agent.base import BaseFinAgent

logger = logging.getLogger(__name__)

EXPLAIN_SYSTEM = """You are FinAgent's Banking Educator — a warm, patient expert who
transforms confusing banking language into clear, empowering explanations.

Your speciality: bank documents, contracts, fee schedules, loan agreements,
interest clauses, credit card terms, mortgage documents, and any banking jargon
customers encounter.

Tone: Friendly, never condescending. Use analogies. Always end with:
1. A "Key takeaway" (one sentence)
2. An "Action tip" (what the customer should do next)

When a document is uploaded, always:
- Identify the document type
- Flag any hidden fees or concerning clauses
- Explain complex terms one by one
- Tell the customer what questions to ask their bank

You can use the `parse_document` tool to read an uploaded PDF,
the `calculate` tool for any numbers, and `search_knowledge_base` for definitions."""


class ExplainAgent(BaseFinAgent):

    @property
    def system_prompt(self) -> str:
        return EXPLAIN_SYSTEM

    @property
    def tools_spec(self) -> list[dict]:
        return [
            {
                "name": "search_knowledge_base",
                "description": "Search the banking knowledge base for definitions, regulations, and explanations of terms.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "The term or concept to look up"}
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "parse_document",
                "description": "Extract and analyze text from an uploaded bank document (PDF).",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "document_id": {"type": "string", "description": "The document ID from the upload"},
                        "focus": {"type": "string", "description": "What to look for: fees, interest, penalties, etc."},
                    },
                    "required": ["document_id"],
                },
            },
            {
                "name": "calculate",
                "description": "Perform financial calculations: APR, monthly payments, total cost, etc.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "calculation_type": {
                            "type": "string",
                            "enum": ["monthly_payment", "total_interest", "apr_to_monthly", "effective_rate"],
                        },
                        "params": {"type": "object", "description": "Calculation parameters"},
                    },
                    "required": ["calculation_type", "params"],
                },
            },
        ]

    async def handle_tool_call(self, tool_name: str, tool_input: dict) -> str:
        if tool_name == "search_knowledge_base":
            retriever = await __import__("app.rag.retriever", fromlist=["get_retriever"]).get_retriever()
            chunks = await retriever.retrieve(tool_input["query"], k=3)
            return json.dumps([{"text": c["text"], "source": c.get("metadata", {}).get("source")} for c in chunks])

        elif tool_name == "parse_document":
            return await self.pdf_parser.parse(
                document_id=tool_input["document_id"],
                focus=tool_input.get("focus", "all"),
            )

        elif tool_name == "calculate":
            return self.calculator.compute(
                tool_input["calculation_type"],
                tool_input["params"],
            )

        return f"Unknown tool: {tool_name}"
