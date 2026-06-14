"""Typed data models shared across agents, IQ layers, and the API.

Using pydantic gives us validation at the boundary (API requests) and clean,
serialisable objects for the reasoning trace that the UI renders.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

# ── Knowledge / grounding ────────────────────────────────────────────────────


class Citation(BaseModel):
    """A grounded, traceable reference returned by Foundry IQ."""

    ref: str = Field(..., description="Inline marker, e.g. 'K1'.")
    source_id: str = Field(..., description="Stable document id, e.g. 'DOC-AZ204'.")
    title: str
    snippet: str
    score: float = 0.0


class GroundingResult(BaseModel):
    live: bool
    query: str
    sub_queries: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    context: str = ""


# ── Work IQ ──────────────────────────────────────────────────────────────────


class WorkContext(BaseModel):
    employee_id: str
    team_id: str
    meeting_hours_per_week: int
    focus_hours_per_week: int
    preferred_learning_slot: str
    timezone: str
    after_hours_activity: str
    busiest_days: list[str] = Field(default_factory=list)
    capacity_constrained: bool = False
    weekly_study_capacity_hours: float = 0.0
    notes: list[str] = Field(default_factory=list)


# ── Fabric IQ (semantic) ─────────────────────────────────────────────────────


class SkillGap(BaseModel):
    skill: str
    priority: Literal["high", "medium", "low"]


class SemanticAssessment(BaseModel):
    """Output of reasoning over the Fabric IQ ontology for one learner."""

    learner_id: str
    role: str
    certification: str
    recommended_hours: int
    skill_gaps: list[SkillGap] = Field(default_factory=list)
    readiness_score: float = 0.0
    readiness_band: Literal["ready", "approaching", "at-risk"] = "at-risk"
    rules_fired: list[str] = Field(default_factory=list)
    rationale: list[str] = Field(default_factory=list)
    next_advancement: str | None = None


# ── Study plan ───────────────────────────────────────────────────────────────


class StudyBlock(BaseModel):
    week: int
    focus_area: str
    hours: float
    day_hint: str
    slot_hint: str
    citations: list[str] = Field(default_factory=list)


class StudyPlan(BaseModel):
    learner_id: str
    certification: str
    total_weeks: int
    weekly_hours: float
    blocks: list[StudyBlock] = Field(default_factory=list)
    capacity_note: str = ""


# ── Engagement ───────────────────────────────────────────────────────────────


class Nudge(BaseModel):
    when: str
    channel: str
    message: str
    rationale: str


# ── Assessment ───────────────────────────────────────────────────────────────


class AssessmentQuestion(BaseModel):
    id: str
    skill: str
    stem: str
    options: list[str]
    answer_index: int
    explanation: str
    citations: list[str] = Field(default_factory=list)


class AssessmentResult(BaseModel):
    learner_id: str
    certification: str
    questions: list[AssessmentQuestion] = Field(default_factory=list)
    estimated_score: float = 0.0
    verdict: Literal["pass", "loop-back"] = "loop-back"
    recommendation: str = ""


# ── Manager insights ─────────────────────────────────────────────────────────


class TeamInsight(BaseModel):
    team_id: str
    learner_count: int
    avg_readiness: float
    at_risk: int
    capacity_constrained: int
    headline: str
    risks: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)


# ── Reasoning trace (the heart of the "Reasoning Agents" story) ──────────────


class ReasoningStep(BaseModel):
    agent: str
    stage: Literal["plan", "retrieve", "reason", "act", "critic", "revise", "route"]
    summary: str
    detail: str = ""
    confidence: float = 1.0
    grounded: bool = False
    duration_ms: int = 0


class CriticReview(BaseModel):
    passed: bool
    score: float
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


# ── Orchestrated response ────────────────────────────────────────────────────


class LearnerJourney(BaseModel):
    """The end-to-end result for a single learner request."""

    learner_id: str
    role: str
    certification: str
    grounding: GroundingResult
    semantic: SemanticAssessment
    work_context: WorkContext
    study_plan: StudyPlan
    nudges: list[Nudge] = Field(default_factory=list)
    assessment: AssessmentResult
    critic: CriticReview
    next_step: str = ""
    trace: list[ReasoningStep] = Field(default_factory=list)


class OrchestrationResponse(BaseModel):
    mode: str
    request: dict[str, Any]
    journey: LearnerJourney | None = None
    team_insight: TeamInsight | None = None
    trace: list[ReasoningStep] = Field(default_factory=list)
    capabilities: dict[str, str] = Field(default_factory=dict)
