"""Agent 4 — Assessment Agent.

Generates grounded, cited practice questions from approved content (Foundry IQ)
and interprets readiness against certification criteria (Fabric IQ). The verdict
feeds back into the planning loop: a learner who isn't ready loops back to study.

Questions are drawn from a synthetic, source-tagged question bank so every item
carries a citation — no ungrounded "made-up" questions.
"""
from __future__ import annotations

import time

from ..models import (
    AssessmentQuestion,
    AssessmentResult,
    GroundingResult,
    SemanticAssessment,
)
from .base import Agent

# Synthetic, source-grounded question bank keyed by skill. Each question cites the
# study-guide document it was derived from (mirrors Foundry IQ grounded generation).
_QUESTION_BANK: dict[str, list[dict]] = {
    "Azure Functions": [
        {
            "stem": "Which Azure Functions feature removes boilerplate connection code for inputs and outputs?",
            "options": ["Bindings", "Slots", "Scale rules", "Health probes"],
            "answer_index": 0,
            "explanation": "Bindings declaratively connect a function to services, removing connection boilerplate.",
            "source_id": "DOC-AZ204",
        }
    ],
    "Storage": [
        {
            "stem": "A blob in the archive tier must be ______ before it can be read.",
            "options": ["compressed", "rehydrated", "encrypted", "replicated"],
            "answer_index": 1,
            "explanation": "Archive-tier blobs are offline and must be rehydrated to an online tier first.",
            "source_id": "DOC-AZ204",
        }
    ],
    "API Development": [
        {
            "stem": "Which Azure service is most appropriate for publishing, securing, and throttling APIs?",
            "options": ["API Management", "Blob Storage", "Key Vault", "Event Grid"],
            "answer_index": 0,
            "explanation": "Azure API Management governs, secures, and throttles APIs.",
            "source_id": "DOC-AZ204",
        }
    ],
    "Security": [
        {
            "stem": "Managed identities primarily help an app to:",
            "options": [
                "authenticate to Azure services without stored secrets",
                "increase storage throughput",
                "compress network traffic",
                "schedule timer triggers",
            ],
            "answer_index": 0,
            "explanation": "Managed identities let code authenticate without storing credentials.",
            "source_id": "DOC-AZ204",
        }
    ],
    "CI/CD": [
        {
            "stem": "What is the primary benefit of a CI/CD pipeline?",
            "options": [
                "Automated, repeatable build-test-deploy so changes ship safely and often",
                "Eliminating the need for source control",
                "Removing the need for monitoring",
                "Guaranteeing zero-cost infrastructure",
            ],
            "answer_index": 0,
            "explanation": "CI/CD automates build, test, and deployment for safe, frequent releases.",
            "source_id": "DOC-AZ400",
        }
    ],
    "Monitoring": [
        {
            "stem": "Why add an instrumentation/monitoring strategy to a release pipeline?",
            "options": [
                "To observe deployments and roll back on regression",
                "To replace source control",
                "To avoid writing tests",
                "To disable approvals",
            ],
            "answer_index": 0,
            "explanation": "Monitoring closes the loop: deploy, observe, and roll back on regression.",
            "source_id": "DOC-AZ400",
        }
    ],
    "GitHub Actions": [
        {
            "stem": "GitHub Actions workflows are defined as:",
            "options": ["YAML files triggered by repository events", "compiled binaries", "SQL scripts", "registry images"],
            "answer_index": 0,
            "explanation": "Workflows are YAML files triggered by repository events.",
            "source_id": "DOC-AZ400",
        }
    ],
    "Stream Analytics": [
        {
            "stem": "Which windowing type groups streaming events into fixed, non-overlapping intervals?",
            "options": ["Tumbling window", "Session window", "Snapshot window", "Static window"],
            "answer_index": 0,
            "explanation": "Tumbling windows are fixed-size and non-overlapping.",
            "source_id": "DOC-DP203",
        }
    ],
    "Data Processing": [
        {
            "stem": "Batch processing is best suited to:",
            "options": [
                "large bounded datasets",
                "unbounded real-time event streams",
                "single-row lookups",
                "interactive dashboards only",
            ],
            "answer_index": 0,
            "explanation": "Batch handles large bounded datasets; streaming handles unbounded events.",
            "source_id": "DOC-DP203",
        }
    ],
    "Data Storage": [
        {
            "stem": "Partitioning large tables primarily improves:",
            "options": ["query performance and parallelism", "encryption strength", "billing accuracy", "UI rendering"],
            "answer_index": 0,
            "explanation": "Partitioning distributes data to improve query performance and parallelism.",
            "source_id": "DOC-DP203",
        }
    ],
}


class AssessmentAgent(Agent):
    def __init__(self) -> None:
        super().__init__(name="Assessment Agent", role="Generate grounded questions and judge readiness.")

    def assess(
        self,
        semantic: SemanticAssessment,
        grounding: GroundingResult,
        n_questions: int = 4,
    ) -> AssessmentResult:
        started = time.perf_counter()

        # Prioritise questions on the learner's skill gaps; fall back to cert skills.
        target_skills = [g.skill for g in semantic.skill_gaps] or list(_QUESTION_BANK.keys())
        # Map grounding citations by source so generated questions can reference them.
        source_to_ref = {c.source_id: c.ref for c in grounding.citations}

        questions: list[AssessmentQuestion] = []
        qid = 1
        for skill in target_skills:
            for q in _QUESTION_BANK.get(skill, []):
                ref = source_to_ref.get(q["source_id"])
                questions.append(
                    AssessmentQuestion(
                        id=f"Q{qid}",
                        skill=skill,
                        stem=q["stem"],
                        options=q["options"],
                        answer_index=q["answer_index"],
                        explanation=q["explanation"],
                        citations=[ref] if ref else [q["source_id"]],
                    )
                )
                qid += 1
                if len(questions) >= n_questions:
                    break
            if len(questions) >= n_questions:
                break

        self.record(
            "act",
            f"Generated {len(questions)} grounded questions across {len(target_skills)} skill area(s)",
            "Each question cites its approved source document.",
            grounded=True,
            started=started,
        )

        # Interpret readiness from the Fabric IQ semantic score (cited, criteria-based).
        estimated = round(semantic.readiness_score * 100, 1)
        verdict = "pass" if semantic.readiness_band == "ready" else "loop-back"
        if verdict == "pass":
            recommendation = (
                f"Ready. Recommend booking {semantic.certification} and lining up "
                f"{semantic.next_advancement or 'the next track'}."
            )
        else:
            top_gap = semantic.skill_gaps[0].skill if semantic.skill_gaps else "weak areas"
            recommendation = (
                f"Not yet ready ({semantic.readiness_band}). Loop back: prioritise '{top_gap}' "
                "and re-assess after the next study block."
            )

        self.record(
            "reason",
            f"Readiness {estimated:.0f}% → verdict '{verdict}'",
            "; ".join(semantic.rationale),
            confidence=0.85,
            started=started,
        )

        return AssessmentResult(
            learner_id=semantic.learner_id,
            certification=semantic.certification,
            questions=questions,
            estimated_score=estimated,
            verdict=verdict,  # type: ignore[arg-type]
            recommendation=recommendation,
        )
