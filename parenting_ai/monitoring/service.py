from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from parenting_ai.repositories.sqlite import SqliteRepository


class MonitoringService:
    def __init__(self, repository: SqliteRepository) -> None:
        self.repository = repository
        self.request_counters: dict[str, int] = defaultdict(int)

    def allow_request(self, key: str) -> bool:
        self.request_counters[key] += 1
        return self.request_counters[key] <= 20

    def record_query(self, query_id: str, latency_ms: float, success: bool) -> None:
        self.repository.insert_metric(
            query_id=query_id,
            metric_name="request_summary",
            metric_value={
                "latency_ms": latency_ms,
                "success": success,
                "captured_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    def summary(self) -> dict:
        metrics = self.repository.list_metrics()
        latencies = [
            metric["metric_value"].get("latency_ms", 0)
            for metric in metrics
            if metric["metric_name"] == "request_summary"
        ]
        successes = [
            metric["metric_value"].get("success", False)
            for metric in metrics
            if metric["metric_name"] == "request_summary"
        ]
        feedback_rows = self.repository.list_feedback()
        feedback_scores = [item["rating"] for item in feedback_rows]
        return {
            "queries_total": len(latencies),
            "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "success_rate": round(sum(1 for flag in successes if flag) / len(successes), 2)
            if successes
            else 0.0,
            "feedback_score": round(sum(feedback_scores) / len(feedback_scores), 2)
            if feedback_scores
            else None,
            "active_documents": self.repository.count_rows("documents"),
        }

    def health(self) -> dict:
        return {
            "status": "ok",
            "database": "ok",
            "documents_loaded": self.repository.count_rows("documents"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }