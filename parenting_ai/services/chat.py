from __future__ import annotations

from parenting_ai.agents.orchestrator import AgentOrchestrator
from parenting_ai.config import AppConfig
from parenting_ai.evaluation.metrics import faithfulness_score
from parenting_ai.evaluation.service import EvaluationService
from parenting_ai.monitoring.service import MonitoringService
from parenting_ai.repositories.sqlite import SqliteRepository


class ChatService:
    def __init__(
        self,
        config: AppConfig,
        repository: SqliteRepository,
        orchestrator: AgentOrchestrator,
        monitoring_service: MonitoringService,
        evaluation_service: EvaluationService,
    ) -> None:
        self.config = config
        self.repository = repository
        self.orchestrator = orchestrator
        self.monitoring_service = monitoring_service
        self.evaluation_service = evaluation_service
        self._seed_documents()

    def ask(
        self,
        user: dict,
        query: str,
        conversation_id: str | None = None,
        trace_id: str | None = None,
    ) -> dict:
        conversation_id = conversation_id or self.repository.create_conversation(
            user_id=user["sub"],
            title=query[:60],
        )

        trace = self.orchestrator.run(query)
        query_id = self.repository.insert_query(
            conversation_id=conversation_id,
            user_id=user["sub"],
            query_text=query,
            rewritten_query=trace["rewrite"]["rewritten_query"],
            answer_text=trace["generation"]["answer"],
            citations=trace["generation"]["citations"],
            verification=trace["verification"],
        )
        context = "\n".join(doc.text for doc in trace["retrieval"]["documents"])
        self.evaluation_service.store_query_metrics(
            query_id=query_id,
            metrics={
                "faithfulness": round(faithfulness_score(trace["generation"]["answer"], context), 3),
                "context_relevance": round(
                    sum(doc.score for doc in trace["retrieval"]["documents"])
                    / max(len(trace["retrieval"]["documents"]), 1),
                    3,
                ),
                "hallucination_risk": trace["verification"]["hallucination_risk"],
                "trace_id": trace_id,
            },
        )
        return {
            "query_id": query_id,
            "conversation_id": conversation_id,
            "answer": trace["generation"]["answer"],
            "citations": trace["generation"]["citations"],
            "agent_trace": {
                "rewrite": trace["rewrite"],
                "verification": trace["verification"],
                "safety": trace["safety"],
            },
            "retrieved_documents": [
                {
                    "chunk_id": doc.chunk_id,
                    "source": doc.source,
                    "score": doc.score,
                    "text": doc.text,
                }
                for doc in trace["retrieval"]["documents"]
            ],
        }

    def _seed_documents(self) -> None:
        chunks = self.orchestrator.retrieval_agent.retrieval_pipeline.chunks
        self.repository.seed_documents(
            [
                {
                    "id": chunk.chunk_id,
                    "source": chunk.metadata["source"],
                    "title": chunk.metadata["title"],
                    "chunk_index": chunk.metadata["chunk_index"],
                    "tags": chunk.metadata["tags"],
                }
                for chunk in chunks
            ]
        )