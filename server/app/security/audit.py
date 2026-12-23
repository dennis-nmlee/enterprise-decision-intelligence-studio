"""Append-only, hash-chained audit trail.

Every consequential action (analysis run, rule change, approval) is logged
with a link to the previous entry's hash, so silent tampering is detectable.
Storage is a JSONL file under the runtime directory - deliberately simple,
fully portable, and easy to ship to a SIEM in a real deployment.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 16


class AuditLog:
    def __init__(self, directory: Path) -> None:
        self.path = directory / "audit" / "audit.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read_entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        entries = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return entries

    def _head_hash(self) -> str:
        entries = self._read_entries()
        return entries[-1]["hash"] if entries else GENESIS

    def record(self, actor: str, action: str, target: str, detail: dict | None = None) -> dict:
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        prev = self._head_hash()
        payload = json.dumps({
            "ts": ts, "actor": actor, "action": action, "target": target,
            "detail": detail or {},
        }, ensure_ascii=False, sort_keys=True)
        entry_hash = hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()[:16]
        entry = json.loads(payload)
        entry["hash"] = entry_hash
        entry["prev"] = prev
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self, limit: int = 200) -> list[dict]:
        return list(reversed(self._read_entries()))[:limit]

    def verify_chain(self) -> bool:
        prev = GENESIS
        for e in self._read_entries():
            payload = json.dumps({
                "ts": e["ts"], "actor": e["actor"], "action": e["action"],
                "target": e["target"], "detail": e["detail"],
            }, ensure_ascii=False, sort_keys=True)
            expected = hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()[:16]
            if e.get("prev") != prev or e.get("hash") != expected:
                return False
            prev = e["hash"]
        return True
