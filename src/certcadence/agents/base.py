"""Base agent: shared identity + reasoning-step recording."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from ..models import ReasoningStep


@dataclass
class Agent:
    name: str
    role: str
    steps: list[ReasoningStep] = field(default_factory=list)

    def record(
        self,
        stage: str,
        summary: str,
        detail: str = "",
        *,
        confidence: float = 1.0,
        grounded: bool = False,
        started: float | None = None,
    ) -> None:
        duration = int((time.perf_counter() - started) * 1000) if started else 0
        self.steps.append(
            ReasoningStep(
                agent=self.name,
                stage=stage,  # type: ignore[arg-type]
                summary=summary,
                detail=detail,
                confidence=confidence,
                grounded=grounded,
                duration_ms=duration,
            )
        )

    def drain(self) -> list[ReasoningStep]:
        out = self.steps
        self.steps = []
        return out
