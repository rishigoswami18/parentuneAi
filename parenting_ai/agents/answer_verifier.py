from __future__ import annotations


class AnswerVerificationAgent:
    def run(self, answer: str, documents: list) -> dict:
        grounded_terms = sum(
            1
            for doc in documents
            if any(token in answer.lower() for token in doc.text.lower().split()[:12])
        )
        faithfulness = grounded_terms / max(len(documents), 1)
        verdict = "approved" if faithfulness >= 0.5 else "needs_review"
        return {
            "verdict": verdict,
            "faithfulness_score": round(min(faithfulness, 1.0), 3),
            "hallucination_risk": "low" if verdict == "approved" else "medium",
        }