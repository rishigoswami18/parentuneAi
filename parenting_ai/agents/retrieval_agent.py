from __future__ import annotations

from parenting_ai.retrieval.pipeline import RetrievalPipeline


class RetrievalAgent:
    def __init__(self, retrieval_pipeline: RetrievalPipeline) -> None:
        self.retrieval_pipeline = retrieval_pipeline

    def run(self, rewritten_query: str, expansion_terms: list[str]) -> dict:
        expanded_query = " ".join([rewritten_query, *expansion_terms]).strip()
        docs = self.retrieval_pipeline.search(expanded_query)
        reranked = self.retrieval_pipeline.rerank_context(docs)
        return {
            "expanded_query": expanded_query,
            "documents": reranked,
        }