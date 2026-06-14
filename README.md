# 🎯 CertCadence

**Multi-agent enterprise certification-readiness orchestrator**
*Microsoft Agents League — Battle #2: Reasoning Agents*

CertCadence helps organisations keep teams certified **without burning them out**.
Five specialised reasoning agents, coordinated by a **Planner → Executor → Critic**
loop, reason across three Microsoft IQ intelligence layers to turn a learner's
certification goal into a grounded, capacity-aware, continuously-verified plan —
and give managers an aggregate, privacy-safe view of workforce readiness.

> ⚠️ **All data is synthetic.** Fabricated identifiers only (`L-1001`, `EMP-001`,
> `TEAM-A`). No real people, no PII, no credentials. For demonstration only.

---

## ✨ Why this wins

| Rubric criterion | How CertCadence delivers |
| --- | --- |
| **Accuracy & Relevance (25%)** | All 5 required agents + a Critic; every recommendation is grounded in cited synthetic sources; verdicts derive from explicit Fabric IQ rules. |
| **Reasoning & Multi-step (25%)** | A real **Planner → Executor → Critic** loop with bounded **self-reflection/revision**, role-based agent specialisation, and a full inspectable reasoning trace. |
| **Creativity & Originality (15%)** | "Cadence-aware" scheduling: Work IQ capacity + burnout guard reshape the plan; the Critic can *revise* a plan it deems unrealistic. |
| **UX & Presentation (15%)** | Polished web studio with a live reasoning-trace visualiser, readiness gauge, and citations — plus a rich CLI and an MCP server for Copilot. |
| **Reliability & Safety (20%)** | Runs **fully offline with zero Azure keys** (deterministic, reproducible); input guardrails, PII refusal, manager-view redaction; telemetry + an eval gate. |

**The killer feature for judges:** it runs end-to-end with **no Azure account and
no API keys**, yet the same code upgrades transparently to live Microsoft Foundry
when configured. You can always demo it.

---

## 🧠 The three Microsoft IQ layers

CertCadence integrates **all three** IQ layers (only one is required):

- **Foundry IQ** — grounded, *cited*, agentic knowledge retrieval. Powers the
  **Learning Path Curator** and **Assessment Agent**. Plans sub-queries, retrieves
  from the approved synthetic corpus, and returns citations (`[K1]`, `[K2]`…).
  Upgrades to live **Azure AI Search** agentic retrieval when configured.
- **Work IQ** — the work-context layer. Interprets synthetic work signals
  (meeting load, focus hours, preferred slots, after-hours activity) into a
  realistic weekly study capacity. Powers the **Engagement Agent** and capacity-aware scheduling.
- **Fabric IQ** — the semantic layer. Reasons over an **ontology** (Learner ↔ Role
  ↔ Certification ↔ Skill) and business **rules** (`R1` pass-threshold, `R2`
  min-hours, `R3` capacity-constrained, `R4` healthy-focus) to compute a readiness
  score and band. Powers the **Study Plan**, **Assessment**, and **Manager Insights** agents.

---

## 🏗️ The agents

| # | Agent | Responsibility | Grounded by |
| - | --- | --- | --- |
| 1 | **Learning Path Curator** | Suggest cited learning content for a role + cert | Foundry IQ |
| 2 | **Study Plan Generator** | Build a sequenced, capacity-aware schedule | Fabric IQ + Work IQ |
| 3 | **Engagement Agent** | Schedule work-aware, burnout-conscious nudges | Work IQ |
| 4 | **Assessment Agent** | Generate cited questions + judge readiness | Foundry IQ + Fabric IQ |
| 5 | **Manager Insights** | Aggregate team readiness & risk (privacy-safe) | Fabric IQ + Work IQ |
| ✓ | **Critic / Verifier** | Verify groundedness, realism, consistency, safety | — |

The **Orchestrator** plans the route, executes the agents, runs the Critic, and —
if checks fail — applies the Critic's suggestions and re-runs (self-reflection),
then routes to *advance* or *loop back into study*.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full flow and diagram.

---

## 🚀 Quick start (offline — no Azure needed)

```powershell
cd CertCadence
python -m venv .venv
.\.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Option A — Web studio
$env:PYTHONPATH = "src"
python -m certcadence               # → http://localhost:8080

# Option B — CLI
$env:PYTHONPATH = "src"
python -m certcadence.cli demo                      # curated multi-scenario showcase
python -m certcadence.cli journey --learner L-1004  # at-risk learner (loops back)
python -m certcadence.cli journey --learner L-1002  # ready learner (advances)
python -m certcadence.cli team --team TEAM-C        # manager team-risk view

# Option C — Evaluation harness (rubric-aligned, gated)
$env:PYTHONPATH = "src"
python -m certcadence.eval
```

> On Windows, set `PYTHONPATH` once per shell (`$env:PYTHONPATH = "src"`), or
> `pip install -e .` to install the `certcadence` console script.

---

## 🔌 Use it inside GitHub Copilot (MCP server)

CertCadence ships an **MCP server** exposing `list_learners`, `learner_journey`,
and `team_readiness` as tools. Registration lives in
[.vscode/mcp.json](.vscode/mcp.json). Once enabled, ask Copilot:

> *"Use certcadence: what is TEAM-C's exam-readiness risk?"*
> *"Run a learner journey for L-1004 and summarise the next step."*

Run the server standalone with:

```powershell
$env:PYTHONPATH = "src"; python -m certcadence.mcp_server
```

---

## ☁️ Going live with Microsoft Foundry

CertCadence auto-detects Azure configuration and upgrades in place — no code
changes. Copy `.env.example` → `.env` and set:

```ini
AZURE_AI_PROJECT_ENDPOINT=...      # enables a Foundry-hosted model
AZURE_SEARCH_ENDPOINT=...          # enables LIVE Foundry IQ agentic retrieval
AZURE_AI_MODEL_DEPLOYMENT=gpt-4o
```

Then `pip install -r requirements-azure.txt`. The `/api/health` badge and the
reasoning trace will report `mode: live`. Authentication uses
`DefaultAzureCredential` (managed identity / `az login`) — **no keys in code**.

### Hosted Agent deployment (Foundry Agent Service)

```powershell
docker build -t certcadence:latest .
# az acr login --name <registry>
# docker tag certcadence:latest <registry>.azurecr.io/certcadence:1.0.0
# docker push <registry>.azurecr.io/certcadence:1.0.0
# Deploy the image as a Hosted Agent; it gets a managed Entra identity + endpoint.
```

The container runs as a non-root user, bakes in **no secrets**, and exposes a
healthcheck. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#hosted-agent-deployment).

---

## 🔐 Responsible AI & data hygiene

- **Synthetic only** — see [data/synthetic](data/synthetic); every file is marked synthetic.
- **Input guardrails** — prompt-injection and PII inputs are refused ([safety.py](src/certcadence/safety.py)).
- **Privacy by design** — manager summaries redact individual identifiers to aggregate level.
- **Transparency** — every run shows which mode (offline/live) and which sources grounded each step.
- **No secrets in source** — `.env` is git-ignored; auth via managed identity.

---

## 🤖 Built with GitHub Copilot

This project was developed using **GitHub Copilot** in VS Code — Agent mode to
scaffold the multi-agent architecture and orchestrator, Chat to design the Fabric
IQ rule engine and Critic checks, and inline completions throughout. See
[docs/COPILOT_USAGE.md](docs/COPILOT_USAGE.md).

---

## 📁 Project layout

```
CertCadence/
├─ src/certcadence/
│  ├─ orchestrator.py        # Planner → Executor → Critic loop
│  ├─ agents/                # 5 specialised agents + critic
│  ├─ iq/                    # foundry_iq, work_iq, fabric_iq
│  ├─ foundry_client.py      # Foundry model (live) + offline fallback
│  ├─ api.py / __main__.py   # FastAPI server
│  ├─ cli.py                 # rich terminal runner
│  ├─ mcp_server.py          # MCP tools for Copilot
│  ├─ eval.py                # gated evaluation harness
│  ├─ safety.py / telemetry.py / models.py / config.py / store.py
├─ web/                      # single-page studio (HTML/CSS/JS)
├─ data/synthetic/           # synthetic learners, signals, ontology, knowledge docs
├─ docs/                     # ARCHITECTURE.md, COPILOT_USAGE.md
├─ Dockerfile / docker-compose.yml
└─ requirements*.txt / .env.example
```

---

## 📜 License

MIT — synthetic demonstration project for the Microsoft Agents League.
