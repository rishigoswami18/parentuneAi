from __future__ import annotations


def precision_at_k(relevant: set[str], retrieved: list[str], k: int) -> float:
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(top_k)


def recall_at_k(relevant: set[str], retrieved: list[str], k: int) -> float:
    if not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(relevant)


def faithfulness_score(answer: str, context: str) -> float:
    answer_terms = {term for term in answer.lower().split() if len(term) > 3}
    context_terms = {term for term in context.lower().split() if len(term) > 3}
    if not answer_terms:
        return 0.0
    return len(answer_terms & context_terms) / len(answer_terms)