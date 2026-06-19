from __future__ import annotations

from parenting_ai.repositories.sqlite import SqliteRepository


class EvaluationService:
    def __init__(self, repository: SqliteRepository) -> None:
        self.repository = repository

    def record_feedback(self, query_id: str, rating: int, comment: str) -> None:
        self.repository.insert_feedback(query_id=query_id, rating=rating, comment=comment)

    def store_query_metrics(self, query_id: str, metrics: dict) -> None:
        self.repository.insert_metric(query_id=query_id, metric_name="query_eval", metric_value=metrics)