"""Runtime configuration and capability detection.

CertCadence has two modes:

* **offline** (default) — deterministic reasoning + local synthetic knowledge.
  Requires no Azure credentials, so judges can always run the full demo.
* **live** — real Microsoft Foundry model + Foundry IQ agentic retrieval, enabled
  automatically when the relevant environment variables are present.

Capability flags are computed once and surfaced in the UI/CLI so the reasoning
trace always states which mode produced each result.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

try:  # optional dependency; absence simply means "no .env file loading"
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass

# Repository root (……/CertCadence) and the synthetic data directory.
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
TRACES_DIR = PROJECT_ROOT / "traces"


@dataclass(frozen=True)
class Settings:
    """Resolved settings + capability flags."""

    port: int
    model_deployment: str
    project_endpoint: str
    search_endpoint: str
    search_index: str
    appinsights_connection: str

    @property
    def foundry_model_live(self) -> bool:
        """True when a live Foundry model endpoint is configured."""
        return bool(self.project_endpoint)

    @property
    def foundry_iq_live(self) -> bool:
        """True when a live Azure AI Search knowledge base is configured."""
        return bool(self.search_endpoint)

    @property
    def telemetry_live(self) -> bool:
        return bool(self.appinsights_connection)

    @property
    def mode(self) -> str:
        return "live" if self.foundry_model_live else "offline"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        port=int(os.getenv("CERTCADENCE_PORT", "8080")),
        model_deployment=os.getenv("AZURE_AI_MODEL_DEPLOYMENT", "gpt-4o"),
        project_endpoint=os.getenv("AZURE_AI_PROJECT_ENDPOINT", "").strip(),
        search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT", "").strip(),
        search_index=os.getenv("AZURE_SEARCH_INDEX", "certcadence-knowledge").strip(),
        appinsights_connection=os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "").strip(),
    )


def capability_report() -> dict[str, str]:
    """Human-readable capability summary for the /health endpoint and CLI banner."""
    s = get_settings()
    return {
        "mode": s.mode,
        "foundry_model": "live (Foundry-hosted)" if s.foundry_model_live else "offline reasoning fallback",
        "foundry_iq": "live (Azure AI Search agentic retrieval)" if s.foundry_iq_live else "offline grounded corpus",
        "work_iq": "synthetic work-signal layer",
        "fabric_iq": "synthetic semantic ontology",
        "telemetry": "Application Insights" if s.telemetry_live else "local JSONL traces",
    }
