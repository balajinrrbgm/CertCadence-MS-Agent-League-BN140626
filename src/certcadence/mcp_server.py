"""CertCadence MCP server.

Exposes the multi-agent certification-readiness workflow as Model Context Protocol
tools so it can be driven directly from GitHub Copilot in VS Code or Copilot CLI.
This satisfies the challenge's "integrate with MCP where it adds real value" goal:
a manager or learner can ask Copilot questions like "what's TEAM-C's exam risk?"
and Copilot calls these grounded, cited tools.

Run:  python -m certcadence.mcp_server
Register in .vscode/mcp.json (see repo) to use inside Copilot.
"""
from __future__ import annotations

import json

from . import store
from .orchestrator import SafetyError, orchestrator

try:
    from mcp.server.fastmcp import FastMCP
except Exception as exc:  # pragma: no cover - dependency guard
    raise SystemExit(
        "The 'mcp' package is required for the MCP server. Install with: pip install mcp"
    ) from exc

mcp = FastMCP("certcadence")


@mcp.tool()
def list_learners() -> str:
    """List the synthetic learners (id, role, certification, team) available."""
    return json.dumps(
        [
            {
                "learner_id": l["learner_id"],
                "role": l["role"],
                "certification": l["certification"],
                "team_id": l["team_id"],
            }
            for l in store.learners()
        ],
        indent=2,
    )


@mcp.tool()
def learner_journey(learner_id: str, topics: str | None = None) -> str:
    """Run the full multi-agent journey for a learner.

    Returns grounded readiness assessment, a capacity-aware study plan, work-aware
    engagement nudges, a cited assessment, the critic review, and the next step.
    """
    try:
        result = orchestrator.run(learner_id=learner_id, topics=topics)
    except SafetyError as e:
        return f"Blocked by safety guardrail ({e.category}): {e.reason}"
    except ValueError as e:
        return str(e)
    j = result.journey
    assert j is not None
    return json.dumps(
        {
            "learner_id": j.learner_id,
            "readiness_band": j.semantic.readiness_band,
            "readiness_score": j.semantic.readiness_score,
            "verdict": j.assessment.verdict,
            "next_step": j.next_step,
            "study_plan": {
                "weeks": j.study_plan.total_weeks,
                "weekly_hours": j.study_plan.weekly_hours,
                "first_focus": j.study_plan.blocks[0].focus_area if j.study_plan.blocks else None,
            },
            "citations": [{"ref": c.ref, "source_id": c.source_id, "title": c.title} for c in j.grounding.citations],
            "critic": {"passed": j.critic.passed, "score": j.critic.score},
        },
        indent=2,
    )


@mcp.tool()
def team_readiness(team_id: str) -> str:
    """Summarise a team's certification readiness and workforce risk (aggregate, privacy-aware)."""
    result = orchestrator.run(team_id=team_id)
    t = result.team_insight
    if t is None:
        return f"No data for team '{team_id}'."
    return json.dumps(
        {
            "team_id": t.team_id,
            "learner_count": t.learner_count,
            "avg_readiness": t.avg_readiness,
            "at_risk": t.at_risk,
            "capacity_constrained": t.capacity_constrained,
            "headline": t.headline,
            "risks": t.risks,
            "actions": t.actions,
        },
        indent=2,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
