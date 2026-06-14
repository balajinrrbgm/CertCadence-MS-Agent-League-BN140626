# CertCadence — Architecture

CertCadence is a multi-agent reasoning system for enterprise certification
readiness. This document describes the agents, the orchestration loop, the three
Microsoft IQ layers, observability, safety, and the hosted-agent deployment story.

---

## 1. System overview

```mermaid
flowchart TB
    U([Learner / Manager request]) --> O

    subgraph ORCH["🧭 Orchestrator — Planner → Executor → Critic"]
        O[Plan route] --> A1
        A1 --> FAB
        FAB --> WRK
        WRK --> A2 --> A3 --> A4 --> CR{Critic\nverify}
        CR -- pass --> RT[Route: advance / loop back]
        CR -- fail --> RV[Revise\nself-reflection] --> A2
    end

    subgraph AGENTS["Specialised agents"]
        A1[1· Learning Path Curator]
        A2[2· Study Plan Generator]
        A3[3· Engagement Agent]
        A4[4· Assessment Agent]
        MI[5· Manager Insights]
    end

    subgraph IQ["Microsoft IQ layers"]
        FIQ[(Foundry IQ\ngrounded + cited)]
        WRK2[(Work IQ\nwork context)]
        FAB2[(Fabric IQ\nsemantic ontology)]
    end

    A1 -. retrieve .-> FIQ
    A4 -. retrieve .-> FIQ
    FAB[Fabric IQ assess] -. rules .-> FAB2
    WRK[Work IQ context] -. signals .-> WRK2
    A3 -. timing .-> WRK2
    MI -. rollup .-> FAB2
    MI -. capacity .-> WRK2

    RT --> R([Response + reasoning trace])
    O --> MI --> R
```

---

## 2. The reasoning loop (Planner → Executor → Critic)

This is the core of the "Reasoning Agents" story. The orchestrator
([orchestrator.py](../src/certcadence/orchestrator.py)) runs four phases:

1. **Plan** — choose the route based on the request (learner journey, team
   insight, or both) and record the intended agent sequence.
2. **Execute** — run each specialised agent in turn, threading the IQ layers
   through. Each agent emits `ReasoningStep`s (stage = `plan`/`retrieve`/`reason`/
   `act`).
3. **Critic** — the Verifier agent runs five objective checks:
   - *groundedness* — Foundry IQ citations are present;
   - *assessment groundedness* — every question cites a source;
   - *capacity realism* — weekly hours fit Work IQ capacity (±25%);
   - *consistency* — pass verdict ⇔ Fabric IQ `ready` band;
   - *skill coverage* — the top-priority gap is sequenced early.
4. **Route / Revise** — if the Critic fails (< 80%), the orchestrator applies the
   Critic's suggestions (e.g. trim weekly hours to capacity), **re-runs** the
   affected agent, and re-verifies — a bounded self-reflection loop. Finally it
   routes to *advance* (book the exam → next cert) or *loop back into study*.

Every step is captured in a single `trace`, rendered live in the web UI and CLI.

---

## 3. Agents and responsibilities

| Agent | Input | Output | Grounding |
| --- | --- | --- | --- |
| **Learning Path Curator** | role, certification, topics | cited grounding result | Foundry IQ agentic retrieval |
| **Study Plan Generator** | semantic assessment, work context, grounding | sequenced weekly plan | Fabric IQ + Work IQ |
| **Engagement Agent** | plan, work context | work-aware nudges | Work IQ |
| **Assessment Agent** | semantic assessment, grounding | cited questions + verdict | Foundry IQ + Fabric IQ |
| **Manager Insights** | team id | aggregate readiness + risk | Fabric IQ + Work IQ |
| **Critic** | all of the above | pass/fail + issues + suggestions | objective checks |

Each agent has a single responsibility (role-based specialisation) and never
reaches outside its grounding source — this keeps reasoning explainable.

---

## 4. Microsoft IQ layers

### Foundry IQ — [`iq/foundry_iq.py`](../src/certcadence/iq/foundry_iq.py)
Agentic retrieval with **sub-query planning** and **citations**.
- *Offline:* BM25-lite ranking over heading-delimited passages of the synthetic
  markdown corpus; returns `[K#]` citations with source ids.
- *Live:* semantic search against an Azure AI Search index (Foundry IQ knowledge
  base) via `DefaultAzureCredential`. Same output shape ⇒ identical trace.

### Work IQ — [`iq/work_iq.py`](../src/certcadence/iq/work_iq.py)
Turns synthetic work signals into a `WorkContext`: derives a realistic weekly
study capacity, flags capacity-constrained learners (>20 meeting hrs/week), and
adds burnout-aware notes (e.g. avoid evening reminders when after-hours activity
is high).

### Fabric IQ — [`iq/fabric_iq.py`](../src/certcadence/iq/fabric_iq.py)
Reasons over an **ontology** (entities + relationships) and **business rules**
(`R1`–`R4`) defined in [semantic_model.json](../data/synthetic/semantic_model.json).
Computes a readiness score (blend of practice score, hours coverage, and a
skill-gap penalty), assigns a band (`ready` / `approaching` / `at-risk`), records
which rules fired and why, and resolves the next advancement step.

---

## 5. Observability & evaluation

- **Telemetry** — [`telemetry.py`](../src/certcadence/telemetry.py) records a span
  per agent and writes a per-run JSONL trace to `traces/`. When
  `APPLICATIONINSIGHTS_CONNECTION_STRING` is set, this can export via OpenTelemetry.
- **Evaluation** — [`eval.py`](../src/certcadence/eval.py) runs all synthetic
  learners and scores groundedness, consistency, capacity realism, critic pass
  rate, and safety block rate. It **gates** (non-zero exit) if any metric
  regresses, making it CI-ready.

---

## 6. Safety & Responsible AI

[`safety.py`](../src/certcadence/safety.py):
- **Input screening** — rejects prompt-injection and inputs containing real-looking
  emails/phone numbers (reinforcing "synthetic only").
- **Manager redaction** — strips individual `L-####` / `EMP-###` identifiers from
  manager-facing prose so shared summaries stay aggregate.
- **Transparency** — every response reports its mode and which sources grounded
  each step; users always know they are interacting with AI over synthetic data.

---

## 7. Hosted Agent deployment

The [Dockerfile](../Dockerfile) packages the orchestrator as a container for
**Foundry Agent Service Hosted Agents**:

1. Build → push the image to **Azure Container Registry**.
2. Deploy as a Hosted Agent; Foundry assigns a managed **Entra ID** identity and a
   dedicated endpoint.
3. At runtime the agent calls Foundry models + Foundry IQ using that identity —
   **no secrets in the image**. The container runs as a non-root user and exposes
   a `/api/health` healthcheck.

Recommended split: keep this orchestrator as the **entry/top-level hosted agent**;
the five specialised agents are sub-tasks it dispatches. Foundry IQ remains the
grounding layer, Fabric IQ the semantic layer, and Work IQ the work-context layer.

---

## 8. Request lifecycle (sequence)

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI / CLI / MCP
    participant O as Orchestrator
    participant C as Curator (Foundry IQ)
    participant F as Fabric IQ
    participant W as Work IQ
    participant P as Study Plan
    participant E as Engagement
    participant A as Assessment
    participant Cr as Critic

    U->>API: run(learner_id)
    API->>O: orchestrate
    O->>C: curate(role, cert) → citations
    O->>F: assess(learner) → readiness band + rules
    O->>W: context(employee) → capacity
    O->>P: generate(plan)
    O->>E: nudges(plan, context)
    O->>A: assess → cited questions + verdict
    O->>Cr: review(all)
    alt Critic fails
        O->>P: revise plan
        O->>Cr: re-verify
    end
    O-->>API: journey + team insight + trace
    API-->>U: rendered result
```
