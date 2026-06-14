"""Agent 1 — Learning Path Curator.

Maps a learner's certification target to grounded, *cited* content using Foundry
IQ agentic retrieval. Returns evidence (citations) rather than free-text claims.
"""
from __future__ import annotations

import time

from ..iq import foundry_iq
from ..models import GroundingResult
from .base import Agent


class LearningPathCurator(Agent):
    def __init__(self) -> None:
        super().__init__(name="Learning Path Curator", role="Suggest grounded, cited learning content.")

    def curate(self, role: str, certification: str, topics: str | None = None) -> GroundingResult:
        started = time.perf_counter()
        goal = f"learning path for a {role} pursuing {certification}"
        if topics:
            goal += f" focusing on {topics}"

        self.record(
            "plan",
            f"Decompose retrieval goal for {certification}",
            "Plan sub-queries covering skill areas, role mapping, and readiness signals.",
            started=started,
        )

        grounding = foundry_iq.retrieve(goal, certification=certification)

        self.record(
            "retrieve",
            f"Foundry IQ returned {len(grounding.citations)} cited sources "
            f"({'live' if grounding.live else 'offline corpus'})",
            "Sub-queries: "
            + " | ".join(grounding.sub_queries)
            + "\nCitations: "
            + ", ".join(f"[{c.ref}] {c.title}" for c in grounding.citations),
            grounded=True,
            confidence=0.9 if grounding.citations else 0.4,
            started=started,
        )
        return grounding
