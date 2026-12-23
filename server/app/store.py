"""Runtime store: cases, editable rules, analysis results.

Rules are packaged with the repo but copied into the runtime directory on
first start, so business owners can edit them (via the API/UI) without
touching the code or the repo. 'Reset' restores the packaged defaults.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .core.config import DATA_DIR, settings
from .core.models import Analysis, Case
from .security.audit import AuditLog

RULE_FILES = {
    "motor_insurance": DATA_DIR / "rules" / "rules_motor_insurance.json",
    "service_complaints": DATA_DIR / "rules" / "rules_service_complaints.json",
}


class Store:
    def __init__(self) -> None:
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
        merged = {**self.rules.get(scenario, {}), **payload}
        merged["scenario"] = scenario
        validate_rules(merged)
        dst = self.runtime / "rules" / f"rules_{scenario}.json"
        dst.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        self.rules[scenario] = merged
        return merged

    def reset_rules(self, scenario: str) -> dict | None:
        src = RULE_FILES.get(scenario)
        if not src:
            return None
        dst = self.runtime / "rules" / f"rules_{scenario}.json"
        dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        self.rules[scenario] = json.loads(dst.read_text(encoding="utf-8"))
        return self.rules[scenario]


def validate_rules(rules: dict) -> None:
    """User-readable validation errors; raises ValueError with bilingual text."""
    problems: list[str] = []
    th = rules.get("thresholds", {})
    for key in ("auto_approve_max", "investigate_score", "auto_compensate_max"):
        if key in th:
            v = th[key]
            if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
                problems.append(f"thresholds.{key} must be a non-negative number / 必须为非负数字")
    cov = rules.get("coverage", {})
    if "deductible" in cov and (not isinstance(cov["deductible"], (int, float)) or cov["deductible"] < 0):
        problems.append("coverage.deductible must be a non-negative number / 必须为非负数字")
    if "limit" in cov and (not isinstance(cov["limit"], (int, float)) or cov["limit"] <= 0):
        problems.append("coverage.limit must be a positive number / 必须为正数")
    ind_key = "fraud_indicators" if "fraud_indicators" in rules else (
        "risk_indicators" if "risk_indicators" in rules else None)
    if ind_key:
        for i, ind in enumerate(rules[ind_key]):
            if not isinstance(ind, dict) or "id" not in ind or "weight" not in ind:
                problems.append(f"{ind_key}[{i}] requires id and weight / 需要 id 与 weight")
            elif not isinstance(ind["weight"], (int, float)) or not (0 <= ind["weight"] <= 100):
                problems.append(f"{ind_key}[{i}].weight must be 0-100 / 权重须在 0-100 之间")
    for i, doc in enumerate(rules.get("required_documents", [])):
        if not isinstance(doc, dict) or "id" not in doc or "label" not in doc:
            problems.append(f"required_documents[{i}] requires id and label / 需要 id 与 label")
    if problems:
        raise ValueError("; ".join(problems))


SCENARIO_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,30}$")


def valid_scenario_name(name: str) -> bool:
    return bool(SCENARIO_NAME_RE.match(name))


store = Store()
