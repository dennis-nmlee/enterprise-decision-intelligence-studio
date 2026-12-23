"""FastAPI application entry point.

Serves the REST API under /api and the static bilingual SPA from web/.
Run:  uvicorn app.main:app --host 127.0.0.1 --port 8000  (from server/)
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .agents.orchestrator import evidence_graph_payload, run_analysis
from .core.config import VERSION, settings
from .engine.studio import analyze as analyze_studio
from .engine.dashboard import compute_metrics, load_ops
from .providers.openai_compat import OpenAICompatProvider
from .providers.simulated import SimulatedProvider
from .store import store, valid_scenario_name
from .security.audit import AuditUnavailable

WEB_DIR = Path(__file__).resolve().parent.parent.parent / "web"

app = FastAPI(
    title="Enterprise Decision Intelligence Studio",
    version=VERSION,
    description="Evidence-led investigation and decision platform (demo). Bilingual EN/ZH, offline-capable.",
)


def get_provider():
    if settings.mode == "live":
        return OpenAICompatProvider.from_settings(settings)
    return SimulatedProvider()


def err(status: int, en: str, zh: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"en": en, "zh": zh})


_alias_key = secrets.token_bytes(32)


def _alias(name: str) -> str:
    # A stable label within this process only. No comments or raw names on disk.
    if re.fullmatch(r"Reviewer-[0-9]{2}", name.strip()):
        return name.strip()
    return "demo-" + hmac.new(_alias_key, name.strip().encode(), hashlib.sha256).hexdigest()[:12]


class AnalyzeBody(BaseModel):
    actor: str = Field(default="demo-user", max_length=80)


class ApproveBody(BaseModel):
    approver: str = Field(max_length=80)
    comment: str = Field(default="", max_length=1000)


class RulesBody(BaseModel):
    payload: dict


class AssumptionsBody(BaseModel):
    implementation_cost: float | None = Field(default=None, ge=0, le=10**12)
    monthly_run_cost: float | None = Field(default=None, ge=0, le=10**12)
    stage_time_reduction: dict[str, float] | None = None


# ------------------------------------------------------------------- meta
@app.get("/api/meta")
def meta() -> dict:
    provider = get_provider()
    return {
        "app": "Enterprise Decision Intelligence Studio",
        "version": VERSION,
        "mode": settings.mode,
        "provider": provider.name,
        "provider_simulated": provider.simulated,
        "reviewer_authenticated": False,
        "simulated_label": {
            "en": ("DETERMINISTIC OFFLINE DEMO - AI narration is simulated; "
                   "all analysis, scores and calculations are computed locally."),
            "zh": ("确定性离线演示 - AI 叙述为模拟输出；所有分析、评分与计算均在本地完成。"),
        },
        "languages": ["en", "zh"],
        "privacy_note": {
            "en": "Use fictional data. Offline narration runs locally. Live narration sends counts and decision flags.",
            "zh": "仅供虚构数据使用。离线摘要在本地生成，实时摘要只发送汇总数与决策标识。",
        },
    }


# ------------------------------------------------------------------ cases
@app.get("/api/cases")
def list_cases() -> list[dict]:
    return [{
        "id": c.id, "scenario": c.scenario, "status": c.status,
        "opened_at": c.opened_at, "summary": c.summary.model_dump(),
        "documents": len(c.documents),
        "analyzed": c.id in store.analyses,
    } for c in store.list_cases()]


@app.get("/api/cases/{case_id}")
def get_case(case_id: str) -> dict:
    case = store.get_case(case_id)
    if not case:
        raise err(404, f"Case {case_id} not found", f"未找到案件 {case_id}")
    return case.model_dump()


@app.get("/api/cases/{case_id}/documents")
def get_documents(case_id: str) -> list[dict]:
    case = store.get_case(case_id)
    if not case:
        raise err(404, f"Case {case_id} not found", f"未找到案件 {case_id}")
    return [d.model_dump() for d in case.documents]


@app.post("/api/cases/{case_id}/analyze")
def analyze_case(case_id: str, body: AnalyzeBody | None = None) -> dict:
    case = store.get_case(case_id)
    if not case:
        raise err(404, f"Case {case_id} not found", f"未找到案件 {case_id}")
    rules = store.get_rules(case.scenario)
    if not rules:
        raise err(422, f"No rule set for scenario '{case.scenario}'",
                  f"场景“{case.scenario}”没有规则集")
    provider = get_provider()
    try:
        analysis = run_analysis(case, rules, load_ops(), provider)
    except Exception:
        store.audit.record(_alias(body.actor if body else "demo-user"), "analyze_error", case_id)
        raise err(500, "Local analysis failed. Check the rules and retry.",
                  "本地分析失败，请检查规则后重试。") from None
    with store.lock:
        if rules is not store.get_rules(case.scenario):
            raise err(409, "Rules changed. Run the analysis again.", "规则已更改，请重新分析。")
        store.audit.record(_alias(body.actor if body else "demo-user"), "analyze", case_id, {
            "findings": len(analysis.findings),
            "decision": analysis.decision.action if analysis.decision else None,
            "provider": analysis.provider_mode,
            "fallback": analysis.provider_fallback,
            "rule_version": analysis.rule_version,
        })
        store.save_analysis(analysis)
    return {"case_id": case_id, "ok": True, "finding_count": len(analysis.findings),
            "provider_mode": analysis.provider_mode, "provider_fallback": analysis.provider_fallback,
            "rule_version": analysis.rule_version}


@app.get("/api/cases/{case_id}/analysis")
def get_analysis(case_id: str) -> dict:
    analysis = store.get_analysis(case_id)
    if not analysis:
        raise err(404, f"No analysis yet for {case_id}. POST /api/cases/{case_id}/analyze first.",
                  f"案件 {case_id} 尚未分析。请先调用 POST /api/cases/{case_id}/analyze。")
    case = store.get_case(case_id)
    graph = evidence_graph_payload(case, analysis)
    return {**analysis.model_dump(), "evidence_graph": graph}


@app.post("/api/cases/{case_id}/approve")
def approve(case_id: str, body: ApproveBody) -> dict:
    with store.lock:
        analysis = store.get_analysis(case_id)
        case = store.get_case(case_id)
        if not analysis or not case or not analysis.decision:
            raise err(422, "Run a current analysis before approving.", "审批前请先按当前规则运行分析。")
        if case.status == "approved":
            raise err(409, "This recommendation was already reviewed.", "该建议已完成审核。")
        decision = analysis.decision
        if decision.requires_human_approval and not body.approver.strip():
            raise err(422, "Use a fictional reviewer alias for this simulated approval.",
                      "模拟审批请填写虚构审核人代号。")
        alias = _alias(body.approver or "demo-user")
        auto = not decision.requires_human_approval
        store.audit.record(alias, "auto_path_confirmed" if auto else "decision_approved", case_id, {
            "action": decision.action, "payout": decision.payout, "rule_version": analysis.rule_version,
            "comment_supplied": bool(body.comment.strip()), "simulated": True,
        })
        case.status = "approved"
        return {"ok": True, "auto_eligible": auto, "simulated": True, "alias": alias}


# ------------------------------------------------------------------ rules
@app.get("/api/rules/{scenario}")
def get_rules(scenario: str) -> dict:
    rules = store.get_rules(scenario)
    if not rules:
        raise err(404, f"No rule set for scenario '{scenario}'", f"场景“{scenario}”没有规则集")
    return rules


@app.put("/api/rules/{scenario}")
def put_rules(scenario: str, body: RulesBody) -> dict:
    if scenario not in store.rules and not valid_scenario_name(scenario):
        raise err(422, "Scenario name must be lowercase letters/digits/underscore.",
                  "场景名须为小写字母、数字或下划线。")
    with store.lock:
        if not store.audit.verify_chain():
            raise AuditUnavailable
        try:
            merged = store.update_rules(scenario, body.payload)
        except ValueError as exc:
            raise err(422, f"Rule validation failed: {exc}", f"规则校验失败：{exc}") from exc
        store.audit.record("business-owner", "rules_updated", scenario,
                           {"version": merged["version"]})
    return merged


@app.post("/api/rules/{scenario}/reset")
def reset_rules(scenario: str) -> dict:
    with store.lock:
        if not store.audit.verify_chain():
            raise AuditUnavailable
        reset = store.reset_rules(scenario)
        if reset is None:
            raise err(404, f"No packaged default for '{scenario}'", f"场景“{scenario}”没有默认规则")
        store.audit.record("business-owner", "rules_reset", scenario, {"version": reset["version"]})
    return reset


@app.get("/api/scenarios")
def scenarios() -> list[dict]:
    out = []
    for name, rules in store.rules.items():
        out.append({
            "scenario": name,
            "version": rules.get("version"),
            "workflow_steps": rules.get("workflow_steps", []),
            "indicator_count": len(rules.get("fraud_indicators", rules.get("risk_indicators", []))),
            "thresholds": rules.get("thresholds", {}),
        })
    return out


# -------------------------------------------------------------- dashboard
@app.get("/api/ops")
def ops_default() -> dict:
    return compute_metrics(load_ops())


@app.post("/api/ops")
def ops_with_assumptions(body: AssumptionsBody) -> dict:
    assumptions: dict = {}
    if body.implementation_cost is not None:
        assumptions["implementation_cost"] = body.implementation_cost
    if body.monthly_run_cost is not None:
        assumptions["monthly_run_cost"] = body.monthly_run_cost
    if body.stage_time_reduction:
        for k, v in body.stage_time_reduction.items():
            if not (isinstance(v, (int, float)) and 0 <= v <= 1):
                raise err(422, f"Reduction for '{k}' must be between 0 and 1.",
                          f"环节“{k}”的降幅须在 0 到 1 之间。")
        assumptions["stage_time_reduction"] = body.stage_time_reduction
    return compute_metrics(load_ops(), assumptions)


# ------------------------------------------------------------------ audit
@app.get("/api/audit")
def audit(limit: int = 100) -> dict:
    return {"entries": store.audit.entries(limit=limit)}


@app.get("/api/audit/verify")
def audit_verify() -> dict:
    return {"chain_valid": store.audit.verify_chain()}


# ---------------------------------------------------------- error shaping
@app.exception_handler(AuditUnavailable)
async def audit_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"error": {
        "en": "Audit storage unavailable. Stop changes and restore a verified local backup.",
        "zh": "审计存储不可用，请暂停更改并恢复已验证的本地备份。",
    }})


@app.exception_handler(RequestValidationError)
async def request_validation_error(request, exc):
    # FastAPI defaults echo bad inputs. Keep free text out of error responses.
    return JSONResponse(status_code=422, content={"error": {
        "en": "Invalid input. Check required fields, lengths and numeric ranges.",
        "zh": "输入无效，请检查必填项、长度和数值范围。",
    }})


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):  # noqa: ANN001
    detail = exc.detail
    if isinstance(detail, dict) and "en" in detail:
        return JSONResponse(status_code=exc.status_code, content={"error": detail})
    return JSONResponse(status_code=exc.status_code, content={"error": {"en": str(detail), "zh": str(detail)}})


@app.post("/api/v2/analyze")
def analyze_editable_case(payload: dict) -> dict:
    """Stateless local parity route. The public app never posts here."""
    try:
        return analyze_studio(payload)
    except ValueError as exc:
        raise err(422, f"Check the case and policy ({exc}).",
                  f"请核对案件和规则（{exc}）。") from exc


# ---------------------------------------------------------------- static
studio_dir = WEB_DIR.parent / "public"
if studio_dir.is_dir():
    app.mount("/studio", StaticFiles(directory=str(studio_dir), html=True), name="studio")
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
