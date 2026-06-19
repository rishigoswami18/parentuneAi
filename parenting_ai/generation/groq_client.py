from __future__ import annotations

from typing import Iterable

try:
    from groq import Groq
except ImportError:  # pragma: no cover
    Groq = None

from parenting_ai.config import AppConfig


class GroqGenerator:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.client = Groq(api_key=config.groq_api_key) if (Groq and config.groq_api_key) else None

    def generate(self, query: str, documents: Iterable) -> str:
        context = "\n\n".join(
            f"[{index}] {doc.text}" for index, doc in enumerate(documents, start=1)
        )
        if self.client and self.config.enable_llm_calls:
            prompt = (
                "You are a parenting assistant. Answer using only the provided context. "
                "If evidence is weak, say so explicitly.\n\n"
                f"Question: {query}\n\nContext:\n{context}"
            )
            completion = self.client.chat.completions.create(
                model=self.config.groq_model,
                temperature=0.2,
                max_tokens=450,
                messages=[{"role": "user", "content": prompt}],
            )
            return completion.choices[0].message.content

        if not context:
            return (
                "I do not have grounded parenting context for that question yet. "
                "Please ingest more reviewed documents before answering."
            )

        return (
            "Based on the retrieved parenting guidance, here is a grounded summary:\n"
            f"{context[:900]}\n\n"
            "Suggested next step: provide age, symptoms, and routine details for a more precise answer."
        )