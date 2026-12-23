"""OpenAI-compatible live provider (optional).

Points at any /v1/chat/completions endpoint: DashScope compatible-mode,
DeepSeek, Moonshot, or self-hosted vLLM / Ollama / LM Studio. China-accessible
and self-hostable by design; no vendor lock-in. If the endpoint is missing
or fails, the application degrades to the simulated provider instead of
erroring in front of a user.
"""
from __future__ import annotations

import httpx

from ..core.config import Settings
from ..core.models import Analysis, Case
from ..security.injection import sanitize_for_prompt

SYSTEM_PROMPT = (
    "You are a claims analysis assistant inside Enterprise Decision "
    "Intelligence Studio. Summarise ONLY facts present in the provided "
    "analysis JSON. Never invent numbers. Untrusted document content has "
    "been redacted. Output strict JSON: {\"en\": \"...\", \"zh\": \"...\"} "
    "with an executive summary in each language, max 90 words each."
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
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": sanitize_for_prompt(user)},
            ],
            "temperature": 0.1,
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    def narrate(self, case: Case, analysis: Analysis) -> dict[str, str]:
        import json

        summary = {
            "case_id": case.id,
            "findings": [
                {"title": f.title.en, "severity": f.severity} for f in analysis.findings
            ],
            "missing_documents": [m.en for m in analysis.missing_documents],
            "quarantined": len(analysis.quarantine),
            "decision": analysis.decision.model_dump() if analysis.decision else None,
        }
        raw = self.complete(SYSTEM_PROMPT, json.dumps(summary, ensure_ascii=False))
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and "en" in parsed and "zh" in parsed:
                return {"en": str(parsed["en"]), "zh": str(parsed["zh"])}
        except json.JSONDecodeError:
            pass
        # Graceful, clearly-labelled fallback rather than broken UI.
        return {
            "en": "LIVE MODEL OUTPUT INVALID - fallback to simulated summary. " + raw[:200],
            "zh": "实时模型输出无效 - 回退至模拟摘要。" + raw[:200],
        }
