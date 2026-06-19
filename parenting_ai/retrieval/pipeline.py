from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

from parenting_ai.config import AppConfig
from parenting_ai.data.ingestion import DocumentCatalogService, DocumentChunk
from parenting_ai.vectorstores.faiss_store import FaissVectorStore


@dataclass(slots=True)
class RetrievedDocument:
    chunk_id: str
    text: str
    score: float
    source: str
    metadata: dict[str, Any]


class RetrievalPipeline:
    def __init__(self, config: AppConfig, document_catalog: DocumentCatalogService) -> None:
        self.config = config
        self.document_catalog = document_catalog
        self.model = SentenceTransformer(config.embedding_model)
        self.chunks = document_catalog.all_chunks()
        self.vector_store = FaissVectorStore(self._embed_chunks(self.chunks))

    def search(self, query: str, top_k: int | None = None) -> list[RetrievedDocument]:
        if not self.chunks:
            return []
        k = top_k or self.config.top_k
        query_embedding = self.model.encode([query])[0]
        semantic_results = self.vector_store.search(query_embedding, top_k=min(k * 2, len(self.chunks)))
        lexical_scores = self._lexical_overlap_scores(query)

        ranked = []
        for idx, semantic_score in semantic_results:
            chunk = self.chunks[idx]
            hybrid_score = (0.75 * semantic_score) + (0.25 * lexical_scores.get(idx, 0.0))
            ranked.append(
                RetrievedDocument(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    score=round(hybrid_score, 4),
                    source=chunk.metadata["source"],
                    metadata=chunk.metadata,
                )
            )

        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:k]

    def _embed_chunks(self, chunks: list[DocumentChunk]) -> np.ndarray:
        if not chunks:
            return np.zeros((0, 384), dtype="float32")
        embeddings = self.model.encode([chunk.text for chunk in chunks])
        return np.array(embeddings, dtype="float32")

    def _lexical_overlap_scores(self, query: str) -> dict[int, float]:
        query_terms = {term for term in query.lower().split() if len(term) > 2}
        scores = {}
        for idx, chunk in enumerate(self.chunks):
            chunk_terms = set(chunk.text.lower().split())
            overlap = len(query_terms & chunk_terms)
            scores[idx] = overlap / max(len(query_terms), 1)
        return scores

    @staticmethod
    def rerank_context(docs: list[RetrievedDocument]) -> list[RetrievedDocument]:
        return sorted(
            docs,
            key=lambda item: (item.score, math.log(len(item.text) + 1)),
            reverse=True,
        )