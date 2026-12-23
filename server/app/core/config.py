"""Application configuration.

All settings have offline-safe defaults. Nothing here requires a network,
an API key or a paid service when EDIS_MODE=offline (the default).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent  # server/app
DATA_DIR = APP_DIR / "data"
VERSION = "1.0.0"


def _env_bool(name: str, default: bool = True) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Settings:
    mode: str = "offline"                      # "offline" | "live"
    host: str = "127.0.0.1"
    port: int = 8000
    runtime_dir: Path = field(default_factory=lambda: Path("./runtime"))
    seed_demo: bool = True

    # Optional live provider (OpenAI-compatible). Empty => offline only.
    provider_base_url: str = ""
    provider_api_key: str = field(default="", repr=False)
    provider_model: str = ""
    provider_timeout: float = 30.0

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            timeout = float(os.environ.get("EDIS_PROVIDER_TIMEOUT_SECONDS", "30"))
        except ValueError:
            timeout = 0
        s = cls(
            mode=os.environ.get("EDIS_MODE", "offline").strip().lower(),
            host=os.environ.get("EDIS_HOST", "127.0.0.1"),
            port=int(os.environ.get("EDIS_PORT", "8000")),
            seed_demo=_env_bool("EDIS_SEED_DEMO", True),
            provider_base_url=os.environ.get("EDIS_PROVIDER_BASE_URL", "").strip(),
            provider_api_key=os.environ.get("EDIS_PROVIDER_API_KEY", "").strip(),
            provider_model=os.environ.get("EDIS_PROVIDER_MODEL", "").strip(),
            provider_timeout=timeout,
        )
        if s.mode not in ("offline", "live"):
            s.mode = "offline"
        if s.mode == "live" and not (s.provider_base_url and s.provider_api_key and s.provider_model and 0 < timeout <= 120):
            # No usable live configuration -> degrade to offline, never fail.
            s.mode = "offline"
        s.runtime_dir = Path(os.environ.get("EDIS_RUNTIME_DIR", "./runtime"))
        return s

    def ensure_runtime(self) -> Path:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        (self.runtime_dir / "audit").mkdir(parents=True, exist_ok=True)
        (self.runtime_dir / "rules").mkdir(parents=True, exist_ok=True)
        return self.runtime_dir


settings = Settings.from_env()
