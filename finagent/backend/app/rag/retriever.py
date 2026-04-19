"""
app/rag/retriever.py

Hybrid retriever: dense (ChromaDB + sentence-transformers) + sparse (BM25).
Results are reranked with a cross-encoder for maximum relevance.

Architecture based on:
- MemoRAG (2025): global memory-enhanced retrieval augmentation
- Hybrid search best practices from ZenML production study (2025)
"""

from __future__ import annotations

import asyncio
import logging
from functools import lru_cache
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Models loaded once at startup
EMBED_MODEL = "all-MiniLM-L6-v2"          # fast, good quality
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class HybridRetriever:
    """
    Combines:
    1. Dense retrieval via ChromaDB cosine similarity
    2. Sparse retrieval via BM25 over the same corpus
    3. Reciprocal Rank Fusion (RRF) to merge results
    4. Cross-encoder reranking of top-K candidates
    """

    def __init__(
        self,
        chroma_client: chromadb.AsyncHttpClient,
        collection_name: str,
        embed_model: SentenceTransformer,
        reranker: CrossEncoder,
    ):
        self.chroma = chroma_client
        self.collection_name = collection_name
        self.embed_model = embed_model
        self.reranker = reranker
        self._bm25: BM25Okapi | None = None
        self._corpus: list[dict] = []

    async def ensure_collection(self):
        self.collection = await self.chroma.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    async def retrieve(self, query: str, k: int = 5) -> list[dict[str, Any]]:
        """
        Full hybrid retrieval pipeline.
        Returns list of dicts: {text, metadata, score}
        """
        await self.ensure_collection()

        # ── Dense retrieval ───────────────────────────────────────────────────
        dense_results = await self._dense_retrieve(query, k=k * 2)

        # ── Sparse BM25 retrieval ─────────────────────────────────────────────
        sparse_results = await self._sparse_retrieve(query, k=k * 2)

        # ── RRF fusion ────────────────────────────────────────────────────────
        fused = self._reciprocal_rank_fusion(dense_results, sparse_results)

        # ── Reranking ─────────────────────────────────────────────────────────
        reranked = await self._rerank(query, fused[:k * 2], top_k=k)

        return reranked

    async def _dense_retrieve(self, query: str, k: int) -> list[dict]:
        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None, lambda: self.embed_model.encode(query).tolist()
        )
        results = await self.collection.query(
            query_embeddings=[embedding],
            n_results=min(k, await self.collection.count() or 1),
            include=["documents", "metadatas", "distances"],
        )
        docs = results["documents"][0]
        metas = results["metadatas"][0]
        dists = results["distances"][0]
        return [
            {"text": doc, "metadata": meta, "score": 1 - dist}
            for doc, meta, dist in zip(docs, metas, dists)
        ]

    async def _sparse_retrieve(self, query: str, k: int) -> list[dict]:
        if not self._bm25 or not self._corpus:
            return []
        tokenized_query = query.lower().split()
        scores = self._bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [
            {**self._corpus[i], "score": float(scores[i])}
            for i in top_indices
            if scores[i] > 0
        ]

    def _reciprocal_rank_fusion(
        self,
        list1: list[dict],
        list2: list[dict],
        k: int = 60,
    ) -> list[dict]:
        """RRF score = sum(1 / (rank + k)) across all lists."""
        scores: dict[str, float] = {}
        docs: dict[str, dict] = {}

        for rank, item in enumerate(list1):
            key = item["text"][:100]  # stable key
            scores[key] = scores.get(key, 0) + 1 / (rank + k)
            docs[key] = item

        for rank, item in enumerate(list2):
            key = item["text"][:100]
            scores[key] = scores.get(key, 0) + 1 / (rank + k)
            docs[key] = item

        ranked_keys = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        return [docs[k] for k in ranked_keys]

    async def _rerank(self, query: str, candidates: list[dict], top_k: int) -> list[dict]:
        if not candidates:
            return []
        pairs = [[query, c["text"]] for c in candidates]
        loop = asyncio.get_event_loop()
        rerank_scores = await loop.run_in_executor(
            None, lambda: self.reranker.predict(pairs)
        )
        scored = sorted(
            zip(candidates, rerank_scores),
            key=lambda x: x[1],
            reverse=True,
        )
        result = []
        for doc, score in scored[:top_k]:
            doc["rerank_score"] = float(score)
            result.append(doc)
        return result

    async def rebuild_bm25_index(self):
        """
        Rebuild in-memory BM25 index from ChromaDB corpus.
        Call after adding documents.
        """
        await self.ensure_collection()
        count = await self.collection.count()
        if count == 0:
            return
        all_docs = await self.collection.get(include=["documents", "metadatas"])
        self._corpus = [
            {"text": doc, "metadata": meta}
            for doc, meta in zip(all_docs["documents"], all_docs["metadatas"])
        ]
        tokenized = [doc["text"].lower().split() for doc in self._corpus]
        self._bm25 = BM25Okapi(tokenized)
        logger.info("BM25 index rebuilt: %d documents", len(self._corpus))


# ── Singleton ──────────────────────────────────────────────────────────────────
_retriever: HybridRetriever | None = None


async def get_retriever() -> HybridRetriever:
    global _retriever
    if _retriever is None:
        chroma_client = await chromadb.AsyncHttpClient(
            host=settings.chroma_host,
            port=settings.chroma_port,
        )
        embed_model = SentenceTransformer(EMBED_MODEL)
        reranker = CrossEncoder(RERANKER_MODEL)
        _retriever = HybridRetriever(
            chroma_client=chroma_client,
            collection_name=settings.chroma_collection,
            embed_model=embed_model,
            reranker=reranker,
        )
        await _retriever.ensure_collection()
    return _retriever
