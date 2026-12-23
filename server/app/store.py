"""Runtime store: cases, editable rules, analysis results.

Rules are packaged with the repo but copied into the runtime directory on
first start, so business owners can edit them (via the API/UI) without
touching the code or the repo. 'Reset' restores the packaged defaults.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from threading import RLock

from .core.config import DATA_DIR, settings
from .core.models import Analysis, Case
from .security.audit import AuditLog

RULE_FILES = {
    "motor_insurance": DATA_DIR / "rules" / "rules_motor_insurance.json",
    "service_complaints": DATA_DIR / "rules" / "rules_service_complaints.json",
}


class Store:
    def __init__(self) -> None:
        self.lock = RLock()  # serialize local single-process analysis commits and rule writes
        self.runtime: Path = settings.ensure_runtime()
        self.audit = AuditLog(self.runtime)
        self.cases: dict[str, Case] = {}
        self.analyses: dict[str, Analysis] = {}
        self.rules: dict[str, dict] = {}
        if settings.seed_demo:
            self._seed_cases()
        self._load_rules()

    # ------------------------------------------------------------- cases
    def _seed_cases(self) -> None:
        for path in sorted((DATA_DIR / "cases").glob("case_*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.cases[data["id"]] = Case(**data)

    def list_cases(self) -> list[Case]:
        return list(self.cases.values())

    def get_case(self, case_id: str) -> Case | None:
        return self.cases.get(case_id)

    def save_analysis(self, analysis: Analysis) -> None:
        self.analyses[analysis.case_id] = analysis
        case = self.cases.get(analysis.case_id)
        if case:
            case.status = "analyzed"

    def get_analysis(self, case_id: str) -> Analysis | None:
        return self.analyses.get(case_id)

    # ------------------------------------------------------------- rules
    def _load_rules(self) -> None:
        for scenario, src in RULE_FILES.items():
            dst = self.runtime / "rules" / f"rules_{scenario}.json"
            if not dst.exists():
                dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            self.rules[scenario] = json.loads(dst.read_text(encoding="utf-8"))
        # Load any additional runtime-only rule sets (new scenarios added via UI).
        for dst in (self.runtime / "rules").glob("rules_*.json"):
            name = dst.stem.replace("rules_", "")
            if name not in self.rules:
                try:
                    self.rules[name] = json.loads(dst.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    continue

    def get_rules(self, scenario: str) -> dict | None:
        return self.rules.get(scenario)

    def update_rules(self, scenario: str, payload: dict) -> dict:
        with self.lock:
            prior = self.rules.get(scenario, {})
            merged = {**prior, **payload}
            for section in ("coverage", "thresholds", "compensation"):
                if isinstance(payload.get(section), dict):
                    merged[section] = {**prior.get(section, {}), **payload[section]}
            merged["scenario"] = scenario
            merged["version"] = prior.get("version", 0) + 1
            validate_rules(merged)
            return self._replace_rules(scenario, merged)

    def reset_rules(self, scenario: str) -> dict | None:
        src = RULE_FILES.get(scenario)
        if not src:
            return None
        with self.lock:
            defaults = json.loads(src.read_text(encoding="utf-8"))
            defaults["version"] = self.rules[scenario]["version"] + 1
            return self._replace_rules(scenario, defaults)

    def _replace_rules(self, scenario: str, rules: dict) -> dict:
        dst = self.runtime / "rules" / f"rules_{scenario}.json"
        tmp = dst.with_suffix(".tmp")
        tmp.write_text(json.dumps(rules, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        tmp.replace(dst)
        self.rules[scenario] = rules
        for case in self.cases.values():
            if case.scenario == scenario:
                self.analyses.pop(case.id, None)
                case.status = "new"
        return rules


def _number(value, maximum=10**12):
    return type(value) in (int, float) and 0 <= value <= maximum


def _bilingual(label):
    return isinstance(label, dict) and all(
        isinstance(label.get(lang), str) and label[lang].strip() for lang in ("en", "zh")
    )


def validate_rules(rules: dict) -> None:
    """Validate each shape read by checks, calculations and the legacy editor."""
    if rules.get("currency", "CNY") != "CNY":
        raise ValueError("Only CNY supported / 仅支持人民币")
    for section in ("coverage", "thresholds", "compensation"):
        items = rules.get(section, {})
        if not isinstance(items, dict):
            raise ValueError(f"{section} must be an object / 必须为对象")
        for key, value in items.items():
            if section == "compensation" and key == "carrier_recovery" and isinstance(value, bool):
                continue
            if not _number(value) or (key == "limit" and not value):
                raise ValueError(f"{section} values must be non-negative, limits positive, up to 10^12 / "
                                 "须为非负数，保额须为正数，上限为一万亿")
    for name in ("fraud_indicators", "risk_indicators", "required_documents", "workflow_steps"):
        rows = rules.get(name, [])
        if not isinstance(rows, list):
            raise ValueError(f"{name} must be an array / 必须为数组")
        seen = set()
        for row in rows:
            if (not isinstance(row, dict) or not isinstance(row.get("id"), str)
                    or not row["id"].strip() or row["id"] in seen):
                raise ValueError(f"{name} requires distinct IDs / 需要唯一标识")
            seen.add(row["id"])
            if name.endswith("indicators"):
                if not _number(row.get("weight"), 100) or not _bilingual(row.get("text")):
                    raise ValueError("Expected weight 0–100 and bilingual text / 权重为 0–100，须有双语说明")
            elif not _bilingual(row.get("label")):
                raise ValueError(f"{name} requires bilingual labels / 须有双语标签")
            if name == "required_documents":
                words = row.get("keywords", [])
                condition = row.get("condition", "always")
                if (not isinstance(words, list) or not all(isinstance(w, str) and w.strip() for w in words)
                        or not isinstance(condition, str) or not re.fullmatch(
                            r"always|refund_status == failed|loss_amount\s*>=\s*[0-9]{1,12}(?:\.[0-9]{1,2})?", condition
                        )):
                    raise ValueError("Check keywords and condition / 请检查关键词及条件")


SCENARIO_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,30}$")


def valid_scenario_name(name: str) -> bool:
    return bool(SCENARIO_NAME_RE.match(name))


store = Store()
