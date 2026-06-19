from __future__ import annotations


class QueryRewriterAgent:
    def run(self, query: str) -> dict:
        rewritten = query.strip()
        if "baby" in rewritten.lower() and "sleep" in rewritten.lower():
            rewritten += " include age-aware sleep routine guidance"
        elif "food" in rewritten.lower():
            rewritten += " include practical meal planning advice"
        return {
            "original_query": query,
            "rewritten_query": rewritten,
            "expansion_terms": self._expansion_terms(rewritten),
        }

    @staticmethod
    def _expansion_terms(query: str) -> list[str]:
        suggestions = []
        lowered = query.lower()
        for term in ["age", "routine", "symptoms", "nutrition", "development"]:
            if term not in lowered:
                suggestions.append(term)
        return suggestions[:3]