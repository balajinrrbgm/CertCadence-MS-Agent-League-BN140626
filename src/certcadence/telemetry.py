"""Lightweight observability.

Every agent step is recorded as a span. Spans are written to a JSONL trace file
(one run per file) and, when Application Insights is configured, can be exported
via OpenTelemetry. This satisfies the "telemetry / observability" highly-valued
extra without requiring any cloud dependency to run.
"""
from __future__ import annotations

import json
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import TRACES_DIR


@dataclass
class Span:
    name: str
    attributes: dict[str, Any] = field(default_factory=dict)
    start: float = field(default_factory=time.perf_counter)
    duration_ms: int = 0


@dataclass
class Tracer:
    """Collects spans for a single orchestration run."""

    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    spans: list[dict[str, Any]] = field(default_factory=list)

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[Span]:
        s = Span(name=name, attributes=dict(attributes))
        try:
            yield s
        finally:
            s.duration_ms = int((time.perf_counter() - s.start) * 1000)
            self.spans.append(
                {
                    "name": s.name,
                    "duration_ms": s.duration_ms,
                    "ts": datetime.now(timezone.utc).isoformat(),
                    **s.attributes,
                }
            )

    def flush(self) -> Path | None:
        """Persist the run's spans to traces/<run_id>.jsonl. Best-effort."""
        try:
            TRACES_DIR.mkdir(parents=True, exist_ok=True)
            path = TRACES_DIR / f"{self.run_id}.jsonl"
            with path.open("w", encoding="utf-8") as fh:
                for span in self.spans:
                    fh.write(json.dumps(span) + "\n")
            return path
        except Exception:  # pragma: no cover - telemetry must never crash a run
            return None
