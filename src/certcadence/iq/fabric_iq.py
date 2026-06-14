"""Fabric IQ — the semantic intelligence layer.

Reasons over the synthetic ontology (Learner ↔ Role ↔ Certification ↔ Skill,
plus business rules R1–R4) to give *business meaning* to raw numbers: it computes
a readiness score, identifies prioritised skill gaps, records which rules fired
and why, and resolves the next advancement step. This is the layer that lets the
agents reason about concepts ("at-risk", "pass threshold") rather than columns.
"""
from __future__ import annotations

from .. import store
from ..models import SemanticAssessment, SkillGap


def assess_learner(learner_id: str) -> SemanticAssessment | None:
    learner = store.find_learner(learner_id)
    if learner is None:
        return None

    model = store.semantic_model()
    cert = store.find_certification(learner["certification"]) or {}
    recommended = int(cert.get("recommended_hours", 20))
    cert_skills: list[str] = list(cert.get("skills", []))

    practice = float(learner.get("practice_score_avg", 0))
    hours = float(learner.get("hours_studied", 0))

    # ── Evaluate ontology rules (Fabric IQ "rules") ──────────────────────────
    rules_fired: list[str] = []
    rationale: list[str] = []

    pass_threshold = practice >= 75
    if pass_threshold:
        rules_fired.append("R1 pass_threshold")
        rationale.append(f"Practice avg {practice:.0f}% meets the 75% readiness threshold (R1).")
    else:
        rationale.append(f"Practice avg {practice:.0f}% is below the 75% threshold (R1).")

    hours_ok = hours >= recommended * 0.8
    if hours_ok:
        rules_fired.append("R2 min_study_hours")
        rationale.append(f"Studied {hours:.0f}h ≥ 80% of the recommended {recommended}h (R2).")
    else:
        rationale.append(f"Studied {hours:.0f}h is below 80% of the recommended {recommended}h (R2).")

    # ── Prioritise skill gaps ────────────────────────────────────────────────
    declared_gaps: list[str] = list(learner.get("skill_gaps", []))
    gaps: list[SkillGap] = []
    for skill in cert_skills:
        if skill in declared_gaps:
            gaps.append(SkillGap(skill=skill, priority="high"))
    # Any declared gap not in the canonical skill list is still worth medium focus.
    for skill in declared_gaps:
        if skill not in cert_skills:
            gaps.append(SkillGap(skill=skill, priority="medium"))

    # ── Readiness score: blend practice score, hours coverage, gap penalty ───
    hours_coverage = min(1.0, hours / max(1, recommended))
    gap_penalty = min(0.3, 0.1 * len([g for g in gaps if g.priority == "high"]))
    readiness = max(0.0, min(1.0, 0.6 * (practice / 100) + 0.4 * hours_coverage - gap_penalty))

    if readiness >= 0.75 and pass_threshold and hours_ok:
        band = "ready"
    elif readiness >= 0.55:
        band = "approaching"
    else:
        band = "at-risk"

    next_adv = model.get("advancement_paths", {}).get(learner["certification"])

    return SemanticAssessment(
        learner_id=learner_id,
        role=learner["role"],
        certification=learner["certification"],
        recommended_hours=recommended,
        skill_gaps=gaps,
        readiness_score=round(readiness, 3),
        readiness_band=band,  # type: ignore[arg-type]
        rules_fired=rules_fired,
        rationale=rationale,
        next_advancement=next_adv,
    )


def team_rollup(team_id: str) -> dict:
    """Aggregate semantic readiness across a team (used by Manager Insights)."""
    members = store.learners_for_team(team_id)
    assessments = [a for a in (assess_learner(m["learner_id"]) for m in members) if a]
    if not assessments:
        return {"team_id": team_id, "count": 0}
    avg = sum(a.readiness_score for a in assessments) / len(assessments)
    at_risk = sum(1 for a in assessments if a.readiness_band == "at-risk")
    return {
        "team_id": team_id,
        "count": len(assessments),
        "avg_readiness": round(avg, 3),
        "at_risk": at_risk,
        "assessments": assessments,
    }
