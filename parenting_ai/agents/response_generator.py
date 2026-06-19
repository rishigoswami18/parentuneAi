from __future__ import annotations

from parenting_ai.generation.groq_client import GroqGenerator


class ResponseGeneratorAgent:
    def __init__(self, generator: GroqGenerator) -> None:
        self.generator = generator

    def run(self, query: str, retrieved_documents: list) -> dict:
        citations = [
            {
                "chunk_id": doc.chunk_id,
                "source": doc.source,
                "title": doc.metadata.get("title"),
                "score": doc.score,
            }
            for doc in retrieved_documents
        ]
        answer = self.generator.generate(query=query, documents=retrieved_documents)
        return {
            "answer": answer,
            "citations": citations,
        }