"""Agent 5 — Manager Insights.

Summarises team-level readiness and workforce risk using Fabric IQ (semantic
roll-up) and Work IQ (capacity signals). Outputs are aggregate and privacy-aware:
individual learner/employee identifiers are redacted from manager-facing prose.
"""
from __future__ import annotations

import time

from .. import store
from ..iq import fabric_iq, work_iq
from ..models import TeamInsight
from ..safety import redact_for_manager
from .base import Agent


class ManagerInsightsAgent(Agent):
    def __init__(self) -> None:
        super().__init__(name="Manager Insights Agent", role="Surface aggregate team readiness & risk.")

    def insight(self, team_id: str) -> TeamInsight:
        started = time.perf_counter()
        rollup = fabric_iq.team_rollup(team_id)
        members = store.learners_for_team(team_id)

        if not members:
            return TeamInsight(
                team_id=team_id,
                learner_count=0,
                avg_readiness=0.0,
                at_risk=0,
                capacity_constrained=0,
                headline=f"No learners on file for {team_id}.",
            )

        # Work IQ capacity signal across the team.
        constrained = 0
        for m in members:
            ctx = work_iq.get_work_context(m["employee_id"])
            if ctx.capacity_constrained:
                constrained += 1

        avg = float(rollup.get("avg_readiness", 0.0))
        at_risk = int(rollup.get("at_risk", 0))

        self.record(
            "reason",
            f"Aggregated {len(members)} learners: avg readiness {avg*100:.0f}%, "
            f"{at_risk} at-risk, {constrained} capacity-constrained",
            "Combines Fabric IQ readiness roll-up with Work IQ capacity flags.",
            started=started,
        )

        risks: list[str] = []
        actions: list[str] = []
        if at_risk:
            risks.append(f"{at_risk} learner(s) are at-risk of failing or stalling.")
            actions.append("Prioritise protected study blocks for at-risk learners before any exam booking.")
        if constrained:
            risks.append(f"{constrained} learner(s) are capacity-constrained (>20 meeting hrs/week).")
            actions.append("Reduce weekly study targets for constrained learners and extend timelines.")
        if not risks:
            risks.append("No major readiness risks detected.")
            actions.append("Maintain cadence; consider advancing ready learners to the next certification.")

        band = "healthy" if avg >= 0.7 else "mixed" if avg >= 0.5 else "at-risk"
        headline = redact_for_manager(
            f"{team_id} certification readiness is {band} (avg {avg*100:.0f}%). "
            f"{at_risk} at-risk, {constrained} capacity-constrained out of {len(members)}."
        )

        self.record(
            "act",
            f"Composed manager summary for {team_id}",
            "Identifiers redacted to aggregate level for privacy.",
            confidence=0.9,
            started=started,
        )

        return TeamInsight(
            team_id=team_id,
            learner_count=len(members),
            avg_readiness=round(avg, 3),
            at_risk=at_risk,
            capacity_constrained=constrained,
            headline=headline,
            risks=risks,
            actions=actions,
        )
