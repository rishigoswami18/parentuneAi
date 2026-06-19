def render_prometheus_metrics(summary: dict) -> str:
    return "\n".join(
        [
            "# HELP parenting_ai_queries_total Total processed queries",
            "# TYPE parenting_ai_queries_total counter",
            f"parenting_ai_queries_total {summary['queries_total']}",
            "# HELP parenting_ai_avg_latency_ms Average latency in milliseconds",
            "# TYPE parenting_ai_avg_latency_ms gauge",
            f"parenting_ai_avg_latency_ms {summary['avg_latency_ms']}",
            "# HELP parenting_ai_success_rate Success rate",
            "# TYPE parenting_ai_success_rate gauge",
            f"parenting_ai_success_rate {summary['success_rate']}",
        ]
    )