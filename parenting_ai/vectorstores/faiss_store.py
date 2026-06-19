from __future__ import annotations

import faiss
import numpy as np


class FaissVectorStore:
    def __init__(self, embeddings: np.ndarray) -> None:
        self.embeddings = embeddings.astype("float32")
        if len(self.embeddings) == 0:
            self.index = None
            return
        faiss.normalize_L2(self.embeddings)
        self.index = faiss.IndexFlatIP(self.embeddings.shape[1])
        self.index.add(self.embeddings)

    def search(self, query_embedding: np.ndarray, top_k: int) -> list[tuple[int, float]]:
        if self.index is None:
            return []
        query = np.array([query_embedding], dtype="float32")
        faiss.normalize_L2(query)
        scores, indices = self.index.search(query, top_k)
        return list(zip(indices[0].tolist(), scores[0].tolist()))