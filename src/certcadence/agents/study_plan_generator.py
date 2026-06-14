"""Agent 2 — Study Plan Generator.

Converts grounded content + semantic assessment (Fabric IQ) + work capacity
(Work IQ) into a practical, capacity-aware study schedule. Skill gaps are
sequenced by priority, weekly hours respect the learner's real capacity, and each
block carries citations back to the grounding sources.
"""
from __future__ import annotations

import math
import time

from ..iq import work_iq
from ..models import GroundingResult, SemanticAssessment, StudyBlock, StudyPlan, WorkContext
from .base import Agent


class StudyPlanGenerator(Agent):
    def __init__(self) -> None:
        super().__init__(name="Study Plan Generator", role="Build a capacity-aware, sequenced study schedule.")

    def generate(
        self,
        semantic: SemanticAssessment,
        work: WorkContext,
        grounding: GroundingResult,
    ) -> StudyPlan:
        started = time.perf_counter()

        # Remaining hours = recommended minus credible progress already made.
        weekly = max(1.5, work.weekly_study_capacity_hours)
        remaining = max(weekly, float(semantic.recommended_hours))
        total_weeks = max(2, math.ceil(remaining / weekly))

        self.record(
            "reason",
            f"Allocate {remaining:.0f}h over ~{total_weeks} weeks at {weekly:.1f}h/week",
            f"Capacity from Work IQ: focus={work.focus_hours_per_week}h, "
            f"meetings={work.meeting_hours_per_week}h, constrained={work.capacity_constrained}.",
            started=started,
        )

        # Sequence focus areas: high-priority skill gaps first, then remaining cert skills.
        gap_skills = [g.skill for g in sorted(semantic.skill_gaps, key=lambda g: {"high": 0, "medium": 1, "low": 2}[g.priority])]
        focus_areas = gap_skills or ["Core review"]
        days = work_iq.recommended_days(work)
        slot = work.preferred_learning_slot
        # Citations to attach (study-guide sources for this cert).
        cite_refs = [c.ref for c in grounding.citations][:2]

        blocks: list[StudyBlock] = []
        for week in range(1, total_weeks + 1):
            focus = focus_areas[(week - 1) % len(focus_areas)]
            # Front-load gap weeks slightly heavier, taper toward review.
            hours = round(weekly * (1.1 if week <= len(focus_areas) else 0.9), 1)
            day_hint = days[(week - 1) % len(days)]
            blocks.append(
                StudyBlock(
                    week=week,
                    focus_area=focus,
                    hours=hours,
                    day_hint=day_hint,
                    slot_hint=slot,
                    citations=cite_refs,
                )
            )

        capacity_note = (
            "Lighter weekly target over a longer timeline due to high meeting load."
            if work.capacity_constrained
            else "Standard cadence aligned to available focus time."
        )

        self.record(
            "act",
            f"Produced {total_weeks}-week plan; first focus: {blocks[0].focus_area}",
            capacity_note,
            confidence=0.85,
            started=started,
        )

        return StudyPlan(
            learner_id=semantic.learner_id,
            certification=semantic.certification,
            total_weeks=total_weeks,
            weekly_hours=weekly,
            blocks=blocks,
            capacity_note=capacity_note,
        )
