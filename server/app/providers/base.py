"""Model provider abstraction.

The platform never talks to a vendor SDK. It talks to this interface.
Two implementations:
- SimulatedProvider: deterministic, offline, zero cost. Produces narration
  from templates computed from the actual analysis output. Every output is
  labelled "simulated".
- OpenAICompatProvider: any OpenAI-compatible HTTP endpoint (DashScope
  compatible-mode, DeepSeek, Moonshot, vLLM, Ollama, LM Studio...).
  Content is injection-sanitised before being sent; output is validated.

Swap vendors by changing three environment variables. Nothing else in the
application knows which provider is active.
"""
from __future__ import annotations

from typing import Protocol

from ..core.models import Analysis, Case


class LLMProvider(Protocol):
    name: str
    simulated: bool

    def narrate(self, case: Case, analysis: Analysis) -> dict[str, str]:
        """Return {"en": ..., "zh": ...} executive narration of a case."""
        ...

    def complete(self, system: str, user: str) -> str:
        """Raw completion - used only by live mode."""
        ...
