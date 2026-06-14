# How GitHub Copilot was used to build CertCadence

GitHub Copilot in VS Code was used throughout the development of CertCadence. This
document satisfies the challenge requirement to document Copilot's role.

## Agent mode — scaffolding the multi-agent system
- Generated the initial package layout (`agents/`, `iq/`, orchestrator, API, CLI).
- Built the **Planner → Executor → Critic** orchestration loop end-to-end, then
  iterated on the self-reflection/revision step across multiple files.
- Created the FastAPI server, the static web studio, and the MCP server together
  in one coordinated pass.

## Chat — design & problem-solving
- Designed the **Fabric IQ rule engine** (`R1`–`R4`) and the readiness-score blend
  (practice score + hours coverage − skill-gap penalty).
- Designed the **Critic's** five objective checks and the thresholds for the eval
  gate.
- Diagnosed and fixed a Windows-console `UnicodeEncodeError` in the rich CLI by
  switching the console to ANSI rendering (`legacy_windows=False`).

## Inline completions
- Accelerated the synthetic data models (pydantic), the BM25-lite ranker in
  Foundry IQ, and the work-capacity heuristics in Work IQ.

## Validation
- Used Copilot Chat to reason about edge cases (unknown learner, empty team,
  injection inputs) and to author the gated evaluation harness that proves
  groundedness, consistency, capacity realism, critic-pass, and safety all score
  1.0 across the synthetic cohort.

## Example prompts used
- *"Build a Planner→Executor→Critic orchestrator that runs five specialised agents
  and records a reasoning trace."*
- *"Add a bounded self-reflection step: if the Critic fails, apply its suggestions
  and re-run the study-plan agent once, then re-verify."*
- *"Write an offline agentic retriever that plans sub-queries and returns citations
  so the trace matches live Foundry IQ."*
- *"Make the manager insights privacy-aware by redacting individual learner ids."*
