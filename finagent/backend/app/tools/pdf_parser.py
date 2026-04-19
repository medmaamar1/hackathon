"""
app/tools/pdf_parser.py

Retrieves parsed text of an uploaded document from ChromaDB by document_id.
Used by the ExplainAgent when the user references an uploaded file.
"""

from __future__ import annotations

import json
import logging

from app.config import get_settings
from app.rag.retriever import get_retriever

logger = logging.getLogger(__name__)
settings = get_settings()


class PDFParser:
    async def parse(self, document_id: str, focus: str = "all") -> str:
        """
        Retrieve all chunks belonging to a document_id from ChromaDB.
        Returns the full text (up to 3000 chars) for the agent to reason over.
        """
        try:
            retriever = await get_retriever()
            await retriever.ensure_collection()

            # Query ChromaDB by metadata filter
            results = await retriever.collection.get(
                where={"document_id": document_id},
                include=["documents", "metadatas"],
            )
            docs = results.get("documents", [])
            if not docs:
                return json.dumps({"error": f"No document found with id={document_id}. Please upload it first."})

            full_text = "\n\n".join(docs)
            # Truncate to avoid blowing context window
            if len(full_text) > 3000:
                full_text = full_text[:3000] + "\n... [truncated]"

            return json.dumps({
                "document_id": document_id,
                "focus": focus,
                "text": full_text,
                "chunk_count": len(docs),
            })
        except Exception as exc:
            logger.error("PDFParser error: %s", exc)
            return json.dumps({"error": str(exc)})
