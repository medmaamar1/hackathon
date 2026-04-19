"""
app/rag/ingestion.py

Document ingestion pipeline.
Loads PDFs, Markdown, and text files → chunks → embeds → stores in ChromaDB.
Also used for user-uploaded bank documents.
"""

from __future__ import annotations

import hashlib
import logging
import re
import uuid
from pathlib import Path
from typing import Iterator

import fitz  # PyMuPDF
from sentence_transformers import SentenceTransformer

from app.config import get_settings
from app.rag.retriever import EMBED_MODEL, get_retriever

logger = logging.getLogger(__name__)
settings = get_settings()

# Chunking parameters (tuned for banking documents)
CHUNK_SIZE = 400       # tokens (approximate — we use characters / 4)
CHUNK_OVERLAP = 80     # tokens overlap to preserve context across chunks


class DocumentIngester:
    """
    Loads documents from disk or bytes, chunks them intelligently,
    embeds them, and upserts into ChromaDB.
    """

    def __init__(self):
        self.embed_model = SentenceTransformer(EMBED_MODEL)

    async def ingest_file(
        self,
        path: Path | str,
        metadata: dict | None = None,
    ) -> int:
        """Ingest a file from disk. Returns number of chunks added."""
        path = Path(path)
        ext = path.suffix.lower()
        meta = {"source": path.name, "type": ext, **(metadata or {})}

        if ext == ".pdf":
            text = self._extract_pdf(path)
        elif ext in (".md", ".txt"):
            text = path.read_text(encoding="utf-8")
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        return await self._process_text(text, meta)

    async def ingest_bytes(
        self,
        data: bytes,
        filename: str,
        metadata: dict | None = None,
    ) -> int:
        """Ingest from raw bytes (e.g., user upload)."""
        meta = {"source": filename, **(metadata or {})}
        if filename.lower().endswith(".pdf"):
            text = self._extract_pdf_bytes(data)
        else:
            text = data.decode("utf-8", errors="replace")
        return await self._process_text(text, meta)

    async def _process_text(self, text: str, metadata: dict) -> int:
        """Chunk, embed, and store text."""
        chunks = list(self._semantic_chunk(text))
        if not chunks:
            logger.warning("No chunks from %s", metadata.get("source"))
            return 0

        embeddings = self.embed_model.encode(chunks, show_progress_bar=False).tolist()

        retriever = await get_retriever()
        await retriever.ensure_collection()

        ids = [self._stable_id(metadata["source"], i) for i in range(len(chunks))]
        metas = [{**metadata, "chunk_index": i, "chunk_total": len(chunks)} for i in range(len(chunks))]

        await retriever.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metas,
        )

        # Rebuild BM25 index
        await retriever.rebuild_bm25_index()

        logger.info("Ingested %d chunks from %s", len(chunks), metadata.get("source"))
        return len(chunks)

    def _semantic_chunk(self, text: str) -> Iterator[str]:
        """
        Paragraph-aware chunking.
        Tries to split on paragraph boundaries first,
        then falls back to sliding window on long paragraphs.
        """
        # Normalise whitespace
        text = re.sub(r"\n{3,}", "\n\n", text.strip())
        paragraphs = text.split("\n\n")

        buffer = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # If adding this paragraph keeps us under chunk size
            if len(buffer) + len(para) < CHUNK_SIZE * 4:  # * 4 chars per token approx
                buffer = (buffer + "\n\n" + para).strip()
            else:
                if buffer:
                    yield buffer
                # If single paragraph is too long, split it
                if len(para) > CHUNK_SIZE * 4:
                    yield from self._sliding_window(para)
                    buffer = ""
                else:
                    buffer = para

        if buffer:
            yield buffer

    def _sliding_window(self, text: str) -> Iterator[str]:
        """Fallback: fixed sliding window for very long paragraphs."""
        step = (CHUNK_SIZE - CHUNK_OVERLAP) * 4
        size = CHUNK_SIZE * 4
        start = 0
        while start < len(text):
            yield text[start : start + size]
            start += step

    @staticmethod
    def _extract_pdf(path: Path) -> str:
        doc = fitz.open(str(path))
        return "\n\n".join(page.get_text() for page in doc)

    @staticmethod
    def _extract_pdf_bytes(data: bytes) -> str:
        doc = fitz.open(stream=data, filetype="pdf")
        return "\n\n".join(page.get_text() for page in doc)

    @staticmethod
    def _stable_id(source: str, index: int) -> str:
        h = hashlib.md5(f"{source}_{index}".encode()).hexdigest()[:12]
        return f"chunk_{h}"
