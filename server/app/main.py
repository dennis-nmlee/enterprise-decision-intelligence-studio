"""FastAPI application entry point.

Serves the REST API under /api and the static bilingual SPA from web/.
Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000  (from server/)
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .agents.orchestrator import evidence_graph_payload, run_analysis
from .core.config import VERSION, settings
from .engine.dashboard import compute_metrics, load_ops
from .providers.openai_compat import OpenAICompatProvider
from .providers.simulated import SimulatedProvider
from .store import store, valid_scenario_name, validate_rules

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


class AnalyzeBody(BaseModel):
    actor: str = "demo-user"


class ApproveBody(BaseModel):
    approver: str
    comment: str = ""


class RulesBody(BaseModel):
    payload: dict


class AssumptionsBody(BaseModel):
    implementation_cost: float | None = None
    monthly_run_cost: float | None = None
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
        "simulated_label": {
            "en": ("DETERMINISTIC OFFLINE DEMO - AI narration is simulated; "
                   "all analysis, scores and calculations are computed locally."),
            "zh": ("确定性离线演示 - AI 叙述为模拟输出；所有分析、评分与计算均在本地完成。"),
        },
        "languages": ["en", "zh"],
        "privacy_note": {
            "en": "Offline mode: no data leaves this server.",
            "zh": "离线模式：任何数据都不会离开本服务器。",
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
    except Exception as exc:  # user-readable failure, never a stack trace
        store.audit.record(body.actor if body else "demo-user", "analyze_error", case_id,
                           {"error": str(exc)[:300]})
        raise err(500, f"Analysis failed: {str(exc)[:200]}",
                  f"分析失败：{str(exc)[:200]}") from exc
    store.save_analysis(analysis)
    store.audit.record(body.actor if body else "demo-user", "analyze", case_id, {
        "findings": len(analysis.findings),
        "decision": analysis.decision.action if analysis.decision else None,
        "provider": provider.name,
    })
    return {"case_id": case_id, "ok": True, "finding_count": len(analysis.findings)}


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
    analysis = store.get_analysis(case_id)
    if not analysis:
        raise err(422, "Run the analysis before approving an outcome.",
                  "审批前请先运行分析。")
    decision = analysis.decision
    if not decision:
        raise err(422, "No decision to approve.", "没有可审批的决策。")
    if not decision.requires_human_approval:
        # Still auditable, but explicit: this path was auto-eligible.
        store.audit.record(body.approver, "auto_path_confirmed", case_id, {"comment": body.comment})
        return {"ok": True, "auto_eligible": True}
    if not body.approver.strip():
        raise err(422, "A named approver is required for consequential decisions.",
                  "重大决策必须由具名审批人确认。")
    store.audit.record(body.approver, "decision_approved", case_id, {
        "action": decision.action, "payout": decision.payout, "comment": body.comment})
    case = store.get_case(case_id)
    if case:
        case.status = "approved"
    return {"ok": True, "auto_eligible": False}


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
    try:
        merged = store.update_rules(scenario, body.payload)
    except ValueError as exc:
        raise err(422, f"Rule validation failed: {exc}", f"规则校验失败：{exc}") from exc
    store.audit.record("business-owner", "rules_updated", scenario,
                       {"version": merged.get("version"), "keys": sorted(body.payload.keys())})
    return merged


@app.post("/api/rules/{scenario}/reset")
def reset_rules(scenario: str) -> dict:
    reset = store.reset_rules(scenario)
    if reset is None:
        raise err(404, f"No packaged default for '{scenario}'", f"场景“{scenario}”没有默认规则")
    store.audit.record("business-owner", "rules_reset", scenario, {})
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
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):  # noqa: ANN001
    detail = exc.detail
    if isinstance(detail, dict) and "en" in detail:
        return JSONResponse(status_code=exc.status_code, content={"error": detail})
    return JSONResponse(status_code=exc.status_code, content={"error": {"en": str(detail), "zh": str(detail)}})


# ---------------------------------------------------------------- static
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
