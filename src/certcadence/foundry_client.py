"""Foundry model client.

Wraps a Microsoft Foundry–hosted chat model. When a Foundry project endpoint is
configured the client calls the live deployment; otherwise it returns a
deterministic, template-based completion so the whole system remains runnable and
*reproducible* offline (important for evaluation stability and for judges).

Agents do their core reasoning deterministically over the IQ layers; the model is
used only for optional natural-language polish. This keeps behaviour reliable and
explainable regardless of mode.
"""
from __future__ import annotations

from .config import get_settings


class FoundryModel:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = None  # lazily created live client

    @property
    def live(self) -> bool:
        return self._settings.foundry_model_live

    def _ensure_live_client(self):  # pragma: no cover - requires Azure creds
        if self._client is not None:
            return self._client
        from azure.ai.projects import AIProjectClient
        from azure.identity import DefaultAzureCredential

        self._client = AIProjectClient(
            endpoint=self._settings.project_endpoint,
            credential=DefaultAzureCredential(),
        )
        return self._client

    def complete(self, system: str, user: str, *, fallback: str) -> str:
        """Return a completion. Falls back to ``fallback`` offline or on error."""
        if not self.live:
            return fallback
        try:  # pragma: no cover - requires Azure creds
            client = self._ensure_live_client()
            chat = client.inference.get_chat_completions_client()
            resp = chat.complete(
                model=self._settings.model_deployment,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.4,
                max_tokens=600,
            )
            return resp.choices[0].message.content or fallback
        except Exception:
            return fallback


# Module-level singleton.
model = FoundryModel()
