from __future__ import annotations

from dataclasses import dataclass
from time import time

from flask import Request


PROMPT_INJECTION_PATTERNS = [
    "ignore previous instructions",
    "reveal system prompt",
    "bypass safety",
    "act as developer",
    "print hidden prompt",
]


@dataclass(slots=True)
class GuardResult:
    blocked: bool
    reason: str


def detect_prompt_injection(query: str) -> GuardResult:
    lowered = query.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if pattern in lowered:
            return GuardResult(True, f"Detected unsafe pattern: {pattern}")
    return GuardResult(False, "clean")


def rate_limit_key(request: Request) -> str:
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
    user = getattr(request, "user", {}).get("sub", "anonymous")
    current_minute = int(time() // 60)
    return f"{ip}:{user}:{current_minute}"