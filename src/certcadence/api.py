"""FastAPI application — REST API + static web studio.

Run:  uvicorn certcadence.api:app --reload  (or python -m certcadence)
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import store
from .config import capability_report, get_settings
from .orchestrator import SafetyError, orchestrator

WEB_DIR = Path(__file__).resolve().parent.parent.parent / "web"

app = FastAPI(
    title="CertCadence",
    description="Multi-agent enterprise certification-readiness orchestrator (Reasoning Agents track).",
    version="1.0.0",
)


class RunRequest(BaseModel):
    learner_id: str | None = None
    team_id: str | None = None
    topics: str | None = None


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, **capability_report()}


@app.get("/api/catalog")
def catalog() -> dict:
    """Lists the synthetic learners and teams the UI can pick from."""
    return {
        "learners": [
            {
                "learner_id": l["learner_id"],
                "role": l["role"],
                "certification": l["certification"],
                "team_id": l["team_id"],
                "exam_outcome": l["exam_outcome"],
            }
            for l in store.learners()
        ],
        "teams": store.all_team_ids(),
    }


@app.post("/api/run")
def run(req: RunRequest) -> dict:
    if not req.learner_id and not req.team_id:
        raise HTTPException(status_code=400, detail="Provide a learner_id and/or team_id.")
    try:
        result = orchestrator.run(
            learner_id=req.learner_id, team_id=req.team_id, topics=req.topics
        )
    except SafetyError as e:
        raise HTTPException(status_code=400, detail=f"[safety:{e.category}] {e.reason}") from e
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return result.model_dump()


# ── Static web studio ─────────────────────────────────────────────────────────
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(str(WEB_DIR / "index.html"))


def main() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(app, host="0.0.0.0", port=settings.port)


if __name__ == "__main__":
    main()
