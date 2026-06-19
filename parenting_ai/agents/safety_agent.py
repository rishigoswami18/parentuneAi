from __future__ import annotations

from parenting_ai.security.guards import detect_prompt_injection


class SafetyAgent:
    def run(self, query: str, answer: str) -> dict:
        query_guard = detect_prompt_injection(query)
        medical_escalation = any(
            phrase in answer.lower()
            for phrase in ["consult a pediatrician", "seek urgent care", "emergency"]
        )
        return {
            "blocked": query_guard.blocked,
            "reason": query_guard.reason,
            "medical_disclaimer_required": medical_escalation,
        }