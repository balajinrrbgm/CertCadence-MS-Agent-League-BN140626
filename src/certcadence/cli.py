"""CertCadence CLI — run the multi-agent workflow from the terminal.

Examples:
    python -m certcadence.cli journey --learner L-1004
    python -m certcadence.cli team --team TEAM-C
    python -m certcadence.cli demo            # runs a curated showcase
"""
from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from . import store
from .config import capability_report
from .orchestrator import SafetyError, orchestrator

# Ensure UTF-8 output so box-drawing / emoji render correctly on Windows consoles.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

# legacy_windows=False makes rich emit standard ANSI escape codes instead of using
# the Win32 console API, which avoids a UnicodeEncodeError crash on some Windows
# code pages. Modern terminals (Windows Terminal, VS Code) render ANSI correctly.
console = Console(legacy_windows=False)

_STAGE_COLOR = {
    "plan": "cyan",
    "retrieve": "magenta",
    "reason": "magenta",
    "act": "white",
    "critic": "yellow",
    "revise": "yellow",
    "route": "cyan",
}
_BAND_COLOR = {"ready": "green", "approaching": "yellow", "at-risk": "red"}


def _banner() -> None:
    caps = capability_report()
    console.print(
        Panel.fit(
            f"[bold]CertCadence[/bold] — multi-agent certification readiness\n"
            f"mode: [bold]{caps['mode']}[/bold]  ·  Foundry IQ: {caps['foundry_iq']}\n"
            f"Work IQ: {caps['work_iq']}  ·  Fabric IQ: {caps['fabric_iq']}",
            border_style="blue",
        )
    )


def _print_trace(trace) -> None:
    tree = Tree("[bold]🧠 Reasoning trace[/bold]")
    for s in trace:
        color = _STAGE_COLOR.get(s.stage, "white")
        grounded = " [green]●grounded[/green]" if s.grounded else ""
        node = tree.add(f"[{color}]{s.stage.upper():8}[/{color}] [bold]{s.agent}[/bold]: {s.summary}{grounded}")
        if s.detail:
            node.add(f"[dim]{s.detail}[/dim]")
    console.print(tree)


def _print_journey(j) -> None:
    band_c = _BAND_COLOR.get(j.semantic.readiness_band, "white")
    console.print(
        Panel(
            f"[bold]{j.learner_id}[/bold] · {j.role} · {j.certification}\n"
            f"Readiness: [{band_c}]{j.semantic.readiness_band}[/{band_c}] "
            f"({j.semantic.readiness_score*100:.0f}%)  ·  "
            f"Verdict: [bold]{j.assessment.verdict}[/bold]\n"
            f"[dim]{'; '.join(j.semantic.rationale)}[/dim]",
            title="Readiness",
            border_style=band_c,
        )
    )

    plan = Table(title=f"📅 Study Plan — {j.study_plan.total_weeks} wks @ {j.study_plan.weekly_hours}h/wk", expand=True)
    plan.add_column("Wk", style="cyan", justify="right")
    plan.add_column("Focus area")
    plan.add_column("Day", style="dim")
    plan.add_column("Slot", style="dim")
    plan.add_column("Hrs", justify="right")
    for b in j.study_plan.blocks:
        plan.add_row(str(b.week), b.focus_area, b.day_hint, b.slot_hint, f"{b.hours}")
    console.print(plan)

    cites = Table(title="📚 Grounding citations (Foundry IQ)", expand=True)
    cites.add_column("Ref", style="cyan")
    cites.add_column("Source", style="dim")
    cites.add_column("Title")
    for c in j.grounding.citations:
        cites.add_row(c.ref, c.source_id, c.title)
    console.print(cites)

    console.print(
        Panel(
            f"score {j.critic.score} · {'PASS' if j.critic.passed else 'NEEDS REVISION'}\n"
            + ("[dim]issues: " + "; ".join(j.critic.issues) + "[/dim]" if j.critic.issues else "[green]all checks passed[/green]"),
            title="✅ Critic review",
            border_style="green" if j.critic.passed else "yellow",
        )
    )
    console.print(Panel(f"→ {j.next_step}", title="Next step", border_style="blue"))
    _print_trace(j.trace)


def _print_team(t) -> None:
    console.print(
        Panel(
            f"{t.headline}\n\n[bold]Risks[/bold]\n- " + "\n- ".join(t.risks) +
            "\n\n[bold]Actions[/bold]\n- " + "\n- ".join(t.actions),
            title=f"👥 Manager Insights — {t.team_id}",
            border_style="magenta",
        )
    )


def cmd_journey(args) -> int:
    try:
        result = orchestrator.run(learner_id=args.learner, topics=args.topics, team_id=args.team)
    except SafetyError as e:
        console.print(f"[red]Blocked by safety guardrail ({e.category}):[/red] {e.reason}")
        return 2
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        return 1
    _print_journey(result.journey)
    if result.team_insight:
        _print_team(result.team_insight)
    return 0


def cmd_team(args) -> int:
    result = orchestrator.run(team_id=args.team)
    _print_team(result.team_insight)
    _print_trace(result.trace)
    return 0


def cmd_demo(_args) -> int:
    console.rule("[bold]Demo 1 — at-risk, capacity-constrained learner (loops back)")
    orchestrator_run_and_print("L-1004")
    console.rule("[bold]Demo 2 — ready learner (advances)")
    orchestrator_run_and_print("L-1002")
    console.rule("[bold]Demo 3 — at-risk team rollup")
    res = orchestrator.run(team_id="TEAM-C")
    _print_team(res.team_insight)
    return 0


def orchestrator_run_and_print(learner_id: str) -> None:
    res = orchestrator.run(learner_id=learner_id)
    _print_journey(res.journey)
    if res.team_insight:
        _print_team(res.team_insight)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="certcadence", description="Multi-agent certification readiness orchestrator.")
    sub = p.add_subparsers(dest="command", required=True)

    j = sub.add_parser("journey", help="Run the full learner journey.")
    j.add_argument("--learner", required=True, help="Learner id, e.g. L-1004")
    j.add_argument("--topics", default=None, help="Optional focus topics")
    j.add_argument("--team", default=None, help="Optional team id for manager view")
    j.set_defaults(func=cmd_journey)

    t = sub.add_parser("team", help="Run a manager team-insight only.")
    t.add_argument("--team", required=True, help="Team id, e.g. TEAM-C")
    t.set_defaults(func=cmd_team)

    d = sub.add_parser("demo", help="Run a curated multi-scenario showcase.")
    d.set_defaults(func=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    _banner()
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
