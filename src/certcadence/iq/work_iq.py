"""Work IQ — the work-context intelligence layer.

Interprets synthetic work-activity signals (meeting load, focus time, preferred
slots, after-hours activity) into a :class:`WorkContext` that downstream agents
use to make scheduling and engagement decisions grounded in how the learner
actually works — not a one-size-fits-all timetable.
"""
from __future__ import annotations

from .. import store
from ..models import WorkContext

# Thresholds mirror the synthetic Workload Insights report (DOC-WORKLOAD).
HIGH_MEETING_LOAD = 20
HEALTHY_FOCUS = 15


def get_work_context(employee_id: str) -> WorkContext:
    signal = store.find_work_signal(employee_id)
    if signal is None:
        # Reasonable neutral default for an unknown employee.
        return WorkContext(
            employee_id=employee_id,
            team_id="UNKNOWN",
            meeting_hours_per_week=18,
            focus_hours_per_week=12,
            preferred_learning_slot="Morning",
            timezone="UTC+00",
            after_hours_activity="medium",
            weekly_study_capacity_hours=3.0,
            notes=["No work signal on file; using neutral defaults."],
        )

    meetings = int(signal["meeting_hours_per_week"])
    focus = int(signal["focus_hours_per_week"])
    constrained = meetings > HIGH_MEETING_LOAD

    # Derive a realistic weekly study capacity from focus time and meeting load.
    # Capacity-constrained learners get a lighter target spread over more weeks.
    base_capacity = focus * 0.30  # devote ~30% of focus time to study
    if constrained:
        base_capacity *= 0.7
    weekly_capacity = max(1.5, round(base_capacity, 1))

    notes: list[str] = []
    if constrained:
        notes.append(
            f"Capacity-constrained: {meetings} meeting hrs/week (>{HIGH_MEETING_LOAD}). "
            "Reduce weekly target and extend timeline."
        )
    if focus < HEALTHY_FOCUS:
        notes.append(f"Low focus time ({focus} hrs/week); protect daytime focus blocks.")
    if signal["after_hours_activity"] == "high":
        notes.append("High after-hours activity; avoid evening reminders to reduce burnout risk.")

    return WorkContext(
        employee_id=employee_id,
        team_id=signal["team_id"],
        meeting_hours_per_week=meetings,
        focus_hours_per_week=focus,
        preferred_learning_slot=signal["preferred_learning_slot"],
        timezone=signal["timezone"],
        after_hours_activity=signal["after_hours_activity"],
        busiest_days=list(signal.get("busiest_days", [])),
        capacity_constrained=constrained,
        weekly_study_capacity_hours=weekly_capacity,
        notes=notes,
    )


def recommended_days(ctx: WorkContext) -> list[str]:
    """Suggest study days that avoid the learner's busiest meeting days."""
    week = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    busy = set(ctx.busiest_days)
    free = [d for d in week if d not in busy]
    return free or week
