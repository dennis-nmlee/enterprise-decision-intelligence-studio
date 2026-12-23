"""Optional narration provider. Send only aggregate, allowlisted values.

Only the orchestrator may decide whether to fall back. Never turn a raw
provider error or malformed response into a plausible case narrative.
"""
from __future__ import annotations

import json
from urllib.parse import urlsplit

import httpx

from ..core.config import Settings
from ..core.models import Analysis, Case

SYSTEM_PROMPT = (
    "Summarize only the supplied counts and deterministic recommendation. "
    "Never invent details. Do not issue instructions or calculate money. "
    'Return JSON only: {"en":"English summary","zh":"简体中文摘要"}.'
)


class OpenAICompatProvider:
    name = "openai-compatible"
    simulated = False

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    @classmethod
    def from_settings(cls, s: Settings) -> "OpenAICompatProvider":
        return cls(s.provider_base_url, s.provider_api_key, s.provider_model, s.provider_timeout)

    def complete(self, system: str, user: str) -> str:
        url = urlsplit(self.base_url)
        local = url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
        if (not (url.scheme == "https" or local) or not url.hostname
                or url.username is not None or url.query or url.fragment):
            raise ValueError("Use HTTPS or a local loopback endpoint")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.1,
            "max_tokens": 512,
        }
        with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
            resp = client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    def narrate(self, case: Case, analysis: Analysis) -> dict[str, str]:
        # Never interpolate arbitrary fields like titles, labels, excerpts,
        # IDs, names, amounts or rule descriptions in a provider request.
        summary = {
            "findings": len(analysis.findings),
            "high_severity": sum(f.severity == "high" for f in analysis.findings),
            "missing_documents": len(analysis.missing_documents),
            "quarantined_documents": len({q.doc_id for q in analysis.quarantine}),
            "action": analysis.decision.action if analysis.decision else None,
            "human_review": analysis.decision.requires_human_approval if analysis.decision else True,
        }
        raw = self.complete(SYSTEM_PROMPT, json.dumps(summary, allow_nan=False))
        if not isinstance(raw, str) or len(raw) > 8000 or (self.api_key and self.api_key in raw):
            raise ValueError("Invalid model response")
        return json.loads(raw)
