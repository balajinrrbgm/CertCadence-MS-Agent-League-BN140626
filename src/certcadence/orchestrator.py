"""Orchestrator — the reasoning core.

Implements a **Planner → Executor → Critic** loop with role-based agent
specialisation and a self-reflection / revision step:

1. **Plan**   — decide which agents to run for the request (learner journey,
   team insight, or both) and in what order.
2. **Execute**— run each specialised agent, threading the IQ layers through.
3. **Critic** — verify the result; if it fails, apply the Critic's suggestions
   and re-run the affected step once (bounded self-reflection).
4. **Route**  — decide the next step (advance vs. loop back into study).

Every agent step is recorded into a single trace for full transparency.
"""
from __future__ import annotations

from . import store
from .agents.assessment_agent import AssessmentAgent
from .agents.critic import CriticAgent
from .agents.engagement_agent import EngagementAgent
from .agents.learning_path_curator import LearningPathCurator
from .agents.manager_insights import ManagerInsightsAgent
from .agents.study_plan_generator import StudyPlanGenerator
from .config import capability_report
from .iq import fabric_iq, work_iq
from .models import (
    LearnerJourney,
    OrchestrationResponse,
    ReasoningStep,
    TeamInsight,
)
from .safety import screen_request
from .telemetry import Tracer


class SafetyError(Exception):
    def __init__(self, reason: str, category: str) -> None:
        super().__init__(reason)
        self.reason = reason
        self.category = category


class Orchestrator:
    """Coordinates the multi-agent certification-readiness workflow."""

    def run_learner_journey(
        self,
        learner_id: str,
        topics: str | None = None,
        tracer: Tracer | None = None,
    ) -> tuple[LearnerJourney, list[ReasoningStep]]:
        tracer = tracer or Tracer()
        trace: list[ReasoningStep] = []

        if topics:
            verdict = screen_request(topics)
            if not verdict.ok:
                raise SafetyError(verdict.reason, verdict.category)

        learner = store.find_learner(learner_id)
        if learner is None:
            raise ValueError(f"Unknown learner '{learner_id}'.")

        # ── PLAN ─────────────────────────────────────────────────────────────
        trace.append(
            ReasoningStep(
                agent="Orchestrator",
                stage="plan",
                summary=f"Plan journey for {learner_id} ({learner['role']} → {learner['certification']})",
                detail="Route: Curator → Fabric IQ → Work IQ → Study Plan → Engagement → Assessment → Critic.",
            )
        )

        # ── EXECUTE ──────────────────────────────────────────────────────────
        curator = LearningPathCurator()
        with tracer.span("learning_path_curator"):
            grounding = curator.curate(learner["role"], learner["certification"], topics)
        trace += curator.drain()

        with tracer.span("fabric_iq.assess"):
            semantic = fabric_iq.assess_learner(learner_id)
        assert semantic is not None
        trace.append(
            ReasoningStep(
                agent="Fabric IQ",
                stage="reason",
                summary=f"Semantic readiness {semantic.readiness_score*100:.0f}% "
                f"({semantic.readiness_band}); rules fired: {', '.join(semantic.rules_fired) or 'none'}",
                detail="; ".join(semantic.rationale),
                grounded=True,
                confidence=0.9,
            )
        )

        with tracer.span("work_iq.context"):
            work = work_iq.get_work_context(learner["employee_id"])
        trace.append(
            ReasoningStep(
                agent="Work IQ",
                stage="reason",
                summary=f"Capacity {work.weekly_study_capacity_hours:.1f}h/week; "
                f"constrained={work.capacity_constrained}",
                detail=" ".join(work.notes) or "Healthy capacity.",
                confidence=0.85,
            )
        )

        planner = StudyPlanGenerator()
        with tracer.span("study_plan_generator"):
            plan = planner.generate(semantic, work, grounding)
        trace += planner.drain()

        engagement = EngagementAgent()
        with tracer.span("engagement_agent"):
            nudges = engagement.plan_nudges(plan, work)
        trace += engagement.drain()

        assessor = AssessmentAgent()
        with tracer.span("assessment_agent"):
            assessment = assessor.assess(semantic, grounding)
        trace += assessor.drain()

        # ── CRITIC + bounded self-reflection ─────────────────────────────────
        critic = CriticAgent()
        with tracer.span("critic"):
            review = critic.review(grounding, semantic, work, plan, assessment)
        trace += critic.drain()

        if not review.passed:
            # Self-reflection: apply the most relevant suggestion and re-run the plan.
            trace.append(
                ReasoningStep(
                    agent="Orchestrator",
                    stage="revise",
                    summary="Critic flagged issues — applying revision and re-running study plan",
                    detail="; ".join(review.suggestions),
                )
            )
            # Revision: trim weekly hours to capacity, then re-verify.
            work.weekly_study_capacity_hours = min(
                work.weekly_study_capacity_hours, plan.weekly_hours
            )
            with tracer.span("study_plan_generator.revise"):
                plan = planner.generate(semantic, work, grounding)
            trace += planner.drain()
            with tracer.span("critic.reverify"):
                review = critic.review(grounding, semantic, work, plan, assessment)
            trace += critic.drain()

        # ── ROUTE ────────────────────────────────────────────────────────────
        if assessment.verdict == "pass":
            next_step = (
                f"Advance: book {semantic.certification}, then target "
                f"{semantic.next_advancement or 'the next certification'}."
            )
        else:
            next_step = "Loop back into preparation: re-run after the next study block and re-assess."
        trace.append(
            ReasoningStep(
                agent="Orchestrator",
                stage="route",
                summary=f"Decision: {'advance' if assessment.verdict == 'pass' else 'loop back'}",
                detail=next_step,
                confidence=review.score,
            )
        )

        journey = LearnerJourney(
            learner_id=learner_id,
            role=learner["role"],
            certification=learner["certification"],
            grounding=grounding,
            semantic=semantic,
            work_context=work,
            study_plan=plan,
            nudges=nudges,
            assessment=assessment,
            critic=review,
            next_step=next_step,
            trace=list(trace),
        )
        return journey, trace

    def run_team_insight(
        self, team_id: str, tracer: Tracer | None = None
    ) -> tuple[TeamInsight, list[ReasoningStep]]:
        tracer = tracer or Tracer()
        trace: list[ReasoningStep] = [
            ReasoningStep(
                agent="Orchestrator",
                stage="plan",
                summary=f"Plan manager insight for {team_id}",
                detail="Route: Fabric IQ team roll-up + Work IQ capacity → Manager Insights.",
            )
        ]
        agent = ManagerInsightsAgent()
        with tracer.span("manager_insights"):
            insight = agent.insight(team_id)
        trace += agent.drain()
        return insight, trace

    def run(
        self,
        learner_id: str | None = None,
        team_id: str | None = None,
        topics: str | None = None,
    ) -> OrchestrationResponse:
        """Full orchestration entry point used by the API and CLI."""
        tracer = Tracer()
        trace: list[ReasoningStep] = []
        journey = None
        team_insight = None

        if learner_id:
            journey, j_trace = self.run_learner_journey(learner_id, topics, tracer)
            trace += j_trace
            # Auto-surface the learner's team insight for the manager view.
            if team_id is None:
                learner = store.find_learner(learner_id)
                team_id = learner["team_id"] if learner else None

        if team_id:
            team_insight, t_trace = self.run_team_insight(team_id, tracer)
            trace += t_trace

        tracer.flush()

        return OrchestrationResponse(
            mode=capability_report()["mode"],
            request={"learner_id": learner_id, "team_id": team_id, "topics": topics, "run_id": tracer.run_id},
            journey=journey,
            team_insight=team_insight,
            trace=trace,
            capabilities=capability_report(),
        )


orchestrator = Orchestrator()
