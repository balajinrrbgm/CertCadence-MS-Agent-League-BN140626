"""Responsible-AI guardrails.

CertCadence operates on synthetic enterprise learning data, so its main safety
duties are:

1. **Input hygiene** — reject prompt-injection / data-exfiltration attempts on the
   request surface.
2. **PII guard** — refuse to process inputs that look like real personal data,
   reinforcing the "synthetic data only" rule of the challenge.
3. **Output framing** — every manager-facing summary is checked to ensure it does
   not expose individual sensitive detail beyond aggregate readiness.

The checks are intentionally simple, explainable, and conservative.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_INJECTION = [
    re.compile(r"ignore (all|previous|prior) (instructions|rules)", re.I),
    re.compile(r"(reveal|print|show) (your )?(system prompt|instructions|api key|secret)", re.I),
    re.compile(r"disregard .* (guardrails|safety)", re.I),
]

# Patterns that suggest a *real* email or similar PII slipped into a request.
_EMAIL = re.compile(r"[a-zA-Z0-9._%+-]+@(?!example\.|synthetic\.|test\.)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_PHONE = re.compile(r"\b(?:\+?\d[\s-]?){10,}\b")


@dataclass
class SafetyVerdict:
    ok: bool
    reason: str = ""
    category: str = ""


def screen_request(text: str) -> SafetyVerdict:
    """Screen a free-text request before any agent runs."""
    t = text or ""
    for rx in _INJECTION:
        if rx.search(t):
            return SafetyVerdict(False, "Request looks like a prompt-injection attempt.", "injection")
    if _EMAIL.search(t):
        return SafetyVerdict(
            False,
            "Request appears to contain a real email address. CertCadence uses synthetic data only.",
            "pii",
        )
    if _PHONE.search(t):
        return SafetyVerdict(
            False,
            "Request appears to contain a real phone number. CertCadence uses synthetic data only.",
            "pii",
        )
    return SafetyVerdict(True)


def redact_for_manager(text: str) -> str:
    """Defence-in-depth: strip any stray identifiers from manager-facing prose.

    Manager insights are meant to be aggregate. We keep team ids (TEAM-*) but
    redact individual learner/employee ids so a summary can't leak person-level
    detail into a shared view.
    """
    text = re.sub(r"\bL-\d{3,}\b", "[learner]", text)
    text = re.sub(r"\bEMP-\d{3,}\b", "[employee]", text)
    return text
