"""Loads the synthetic datasets once and exposes typed lookups.

All data here is synthetic (fabricated identifiers, no PII) per the challenge
requirement. The store is the single source of truth the IQ layers reason over.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from .config import DATA_DIR


def _load(name: str) -> dict[str, Any]:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def learners() -> list[dict[str, Any]]:
    return _load("learners.json")["learners"]


@lru_cache(maxsize=1)
def work_signals() -> list[dict[str, Any]]:
    return _load("work_signals.json")["signals"]


@lru_cache(maxsize=1)
def semantic_model() -> dict[str, Any]:
    return _load("semantic_model.json")


def find_learner(learner_id: str) -> dict[str, Any] | None:
    return next((l for l in learners() if l["learner_id"] == learner_id), None)


def find_work_signal(employee_id: str) -> dict[str, Any] | None:
    return next((w for w in work_signals() if w["employee_id"] == employee_id), None)


def find_certification(cert_id: str) -> dict[str, Any] | None:
    return next((c for c in semantic_model()["certifications"] if c["id"] == cert_id), None)


def learners_for_team(team_id: str) -> list[dict[str, Any]]:
    return [l for l in learners() if l.get("team_id") == team_id]


def all_team_ids() -> list[str]:
    return sorted({l["team_id"] for l in learners()})
