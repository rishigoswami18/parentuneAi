from __future__ import annotations

from parenting_ai.agents.answer_verifier import AnswerVerificationAgent
from parenting_ai.agents.query_rewriter import QueryRewriterAgent
from parenting_ai.agents.response_generator import ResponseGeneratorAgent
from parenting_ai.agents.retrieval_agent import RetrievalAgent
from parenting_ai.agents.safety_agent import SafetyAgent
from parenting_ai.config import AppConfig
from parenting_ai.generation.groq_client import GroqGenerator
from parenting_ai.retrieval.pipeline import RetrievalPipeline


class AgentOrchestrator:
    def __init__(self, config: AppConfig, retrieval_pipeline: RetrievalPipeline) -> None:
        self.query_rewriter = QueryRewriterAgent()
        self.retrieval_agent = RetrievalAgent(retrieval_pipeline)
        self.generator_agent = ResponseGeneratorAgent(GroqGenerator(config))
        self.verifier_agent = AnswerVerificationAgent()
        self.safety_agent = SafetyAgent()

    def run(self, query: str) -> dict:
        rewrite_result = self.query_rewriter.run(query)
        retrieval_result = self.retrieval_agent.run(
            rewrite_result["rewritten_query"],
            rewrite_result["expansion_terms"],
        )
        generation_result = self.generator_agent.run(
            query=rewrite_result["rewritten_query"],
            retrieved_documents=retrieval_result["documents"],
        )
        verification_result = self.verifier_agent.run(
            answer=generation_result["answer"],
            documents=retrieval_result["documents"],
        )
        safety_result = self.safety_agent.run(query, generation_result["answer"])
        return {
            "rewrite": rewrite_result,
            "retrieval": retrieval_result,
            "generation": generation_result,
            "verification": verification_result,
            "safety": safety_result,
        }