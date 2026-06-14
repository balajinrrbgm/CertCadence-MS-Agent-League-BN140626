"""Agent 3 — Engagement Agent.

Uses Work IQ context to schedule supportive nudges that fit the learner's real
rhythm: it aligns to the preferred learning slot, avoids the busiest meeting
days, and never pushes evening reminders at people already high on after-hours
activity (burnout-aware).
"""
from __future__ import annotations

import time

from ..iq import work_iq
from ..models import Nudge, StudyPlan, WorkContext
from .base import Agent


class EngagementAgent(Agent):
    def __init__(self) -> None:
        super().__init__(name="Engagement Agent", role="Schedule work-aware, burnout-conscious nudges.")

    def plan_nudges(self, plan: StudyPlan, work: WorkContext) -> list[Nudge]:
        started = time.perf_counter()
        days = work_iq.recommended_days(work)
        slot = work.preferred_learning_slot

        # Burnout guard: if after-hours activity is high, never use evening slots.
        effective_slot = slot
        guard_note = ""
        if work.after_hours_activity == "high" and slot.lower() == "evening":
            effective_slot = "Morning"
            guard_note = " (shifted off evening to reduce burnout risk)"

        self.record(
            "reason",
            f"Align nudges to {effective_slot} on {', '.join(days)}{guard_note}",
            f"Avoiding busiest days {work.busiest_days or 'none'}; "
            f"after-hours activity = {work.after_hours_activity}.",
            started=started,
        )

        nudges: list[Nudge] = [
            Nudge(
                when=f"{days[0]} {effective_slot.lower()}",
                channel="Teams",
                message=f"Kick-off: this week's focus is '{plan.blocks[0].focus_area}' "
                f"({plan.blocks[0].hours}h). You've got a clear {effective_slot.lower()} window.",
                rationale="Start of week, on a low-meeting day, in the preferred slot.",
            ),
            Nudge(
                when=f"{days[min(1, len(days)-1)]} {effective_slot.lower()}",
                channel="Email",
                message="Mid-week check-in: log your practice score so the plan can adapt.",
                rationale="Keeps the planning loop fed without disrupting peak work periods.",
            ),
        ]
        if work.capacity_constrained:
            nudges.append(
                Nudge(
                    when="Friday focus block",
                    channel="Calendar hold",
                    message="Protected 60-min study hold — your meeting load is high this week.",
                    rationale="Capacity-constrained learners need protected time, not more reminders.",
                )
            )

        self.record(
            "act",
            f"Scheduled {len(nudges)} work-aware nudges",
            "; ".join(n.when for n in nudges),
            confidence=0.8,
            started=started,
        )
        return nudges
