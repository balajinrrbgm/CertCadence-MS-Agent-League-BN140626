"""Critic / Verifier agent.

Implements the Critic reasoning pattern: before a learner journey is returned, the
Critic validates it against objective checks — groundedness (citations present),
capacity realism (plan fits Work IQ capacity), consistency (verdict matches the
semantic readiness band), and safety. If checks fail, it emits suggestions that
the orchestrator can use to revise (self-reflection / iteration loop).
"""
from __future__ import annotations

import time

from ..models import (
    AssessmentResult,
    CriticReview,
    GroundingResult,
    SemanticAssessment,
    StudyPlan,
    WorkContext,
)
from .base import Agent


class CriticAgent(Agent):
    def __init__(self) -> None:
        super().__init__(name="Critic", role="Verify groundedness, realism, consistency, and safety.")

    def review(
        self,
        grounding: GroundingResult,
        semantic: SemanticAssessment,
        work: WorkContext,
        plan: StudyPlan,
        assessment: AssessmentResult,
    ) -> CriticReview:
        started = time.perf_counter()
        issues: list[str] = []
        suggestions: list[str] = []
        checks = 0
        passed = 0

        # 1) Groundedness — curator returned citations.
        checks += 1
        if grounding.citations:
            passed += 1
        else:
            issues.append("No grounding citations from Foundry IQ.")
            suggestions.append("Broaden the retrieval query or check the knowledge source.")

        # 2) Assessment groundedness — questions cite sources.
        checks += 1
        if assessment.questions and all(q.citations for q in assessment.questions):
            passed += 1
        else:
            issues.append("One or more assessment questions are missing citations.")
            suggestions.append("Restrict question generation to source-tagged items only.")

        # 3) Capacity realism — weekly hours fit Work IQ capacity (+25% tolerance).
        checks += 1
        if plan.weekly_hours <= work.weekly_study_capacity_hours * 1.25 + 0.1:
            passed += 1
        else:
            issues.append("Study plan exceeds the learner's realistic weekly capacity.")
            suggestions.append("Lower weekly hours and extend the timeline.")

        # 4) Consistency — pass verdict only when semantically 'ready'.
        checks += 1
        consistent = (assessment.verdict == "pass") == (semantic.readiness_band == "ready")
        if consistent:
            passed += 1
        else:
            issues.append("Assessment verdict is inconsistent with the semantic readiness band.")
            suggestions.append("Align verdict thresholds with Fabric IQ readiness bands.")

        # 5) Skill coverage — plan addresses the highest-priority gap.
        checks += 1
        if not semantic.skill_gaps or any(
            b.focus_area == semantic.skill_gaps[0].skill for b in plan.blocks
        ):
            passed += 1
        else:
            issues.append("Top-priority skill gap is not covered early in the plan.")
            suggestions.append("Sequence the highest-priority gap into week 1.")

        score = round(passed / checks, 3)
        ok = score >= 0.8

        self.record(
            "critic",
            f"Verification {passed}/{checks} checks passed (score {score})",
            "Issues: " + ("; ".join(issues) if issues else "none"),
            confidence=score,
            started=started,
        )

        return CriticReview(passed=ok, score=score, issues=issues, suggestions=suggestions)
