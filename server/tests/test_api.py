"""API tests: routes, i18n error shapes, rules CRUD, audit, dashboard."""
import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(fresh_store, monkeypatch):
    monkeypatch.chdir(fresh_store.runtime.parent)  # keep runtime stable
    from app import main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app)


def test_meta_offline(client):
    meta = client.get("/api/meta").json()
    assert meta["mode"] == "offline"
    assert meta["provider_simulated"] is True
    assert set(meta["languages"]) == {"en", "zh"}
    assert "simulated" in meta["simulated_label"]["en"].lower()
    assert "模拟" in meta["simulated_label"]["zh"]


def test_cases_listed(client):
    cases = client.get("/api/cases").json()
    ids = {c["id"] for c in cases}
    assert {"CLM-2026-0417", "CLM-2026-0412", "CMP-2026-0231"} <= ids
    for c in cases:
        assert c["summary"]["en"] and c["summary"]["zh"]


def test_unknown_case_bilingual_404(client):
    resp = client.get("/api/cases/NOPE")
    assert resp.status_code == 404
    err = resp.json()["error"]
    assert err["en"] and err["zh"]


def test_analysis_before_and_after(client):
    cid = "CLM-2026-0417"
    assert client.get(f"/api/cases/{cid}/analysis").status_code == 404
    r = client.post(f"/api/cases/{cid}/analyze", json={"actor": "test"})
    assert r.status_code == 200
    payload = client.get(f"/api/cases/{cid}/analysis").json()
    assert payload["decision"]["action"] == "investigate"
    assert payload["evidence_graph"]["nodes"]
    assert payload["provider_mode"] == "offline_simulated"


def test_analysis_second_run_is_identical(client):
    cid = "CLM-2026-0412"
    client.post(f"/api/cases/{cid}/analyze")
    a1 = client.get(f"/api/cases/{cid}/analysis").json()
    import json as j
    # strip volatile timestamp
    a1.pop("generated_at")
    client.post(f"/api/cases/{cid}/analyze")
    a2 = client.get(f"/api/cases/{cid}/analysis").json()
    a2.pop("generated_at")
    assert j.dumps(a1, sort_keys=True) == j.dumps(a2, sort_keys=True)


def test_rules_get_put_reset(client):
    rules = client.get("/api/rules/motor_insurance").json()
    assert rules["thresholds"]["auto_approve_max"] == 5000
    # Business owner lowers the auto-approval threshold.
    rules["thresholds"]["auto_approve_max"] = 3000
    put = client.put("/api/rules/motor_insurance", json={"payload": rules})
    assert put.status_code == 200
    assert client.get("/api/rules/motor_insurance").json()["thresholds"]["auto_approve_max"] == 3000
    # Invalid value rejected with bilingual error.
    bad = client.put("/api/rules/motor_insurance", json={"payload": {"thresholds": {"auto_approve_max": -5}}})
    assert bad.status_code == 422
    assert "must be" in bad.json()["error"]["en"]
    # Reset restores packaged defaults.
    reset = client.post("/api/rules/motor_insurance/reset")
    assert reset.status_code == 200
    assert client.get("/api/rules/motor_insurance").json()["thresholds"]["auto_approve_max"] == 5000


def test_rule_change_changes_outcome(client):
    cid = "CLM-2026-0412"
    client.post(f"/api/cases/{cid}/analyze")
    assert client.get(f"/api/cases/{cid}/analysis").json()["decision"]["action"] == "approve_payout"
    rules = client.get("/api/rules/motor_insurance").json()
    rules["coverage"]["deductible"] = 4000
    client.put("/api/rules/motor_insurance", json={"payload": rules})
    client.post(f"/api/cases/{cid}/analyze")
    payout = client.get(f"/api/cases/{cid}/analysis").json()["decision"]["payout"]
    assert payout == pytest.approx(800.0)  # 4800 - 4000


def test_approval_requires_named_human(client):
    cid = "CLM-2026-0417"
    client.post(f"/api/cases/{cid}/analyze")
    r = client.post(f"/api/cases/{cid}/approve", json={"approver": "  ", "comment": ""})
    assert r.status_code == 422
    ok = client.post(f"/api/cases/{cid}/approve", json={"approver": "Reviewer-01", "comment": "agree"})
    assert ok.status_code == 200
    assert ok.json()["ok"] is True


def test_auto_path_confirmed_without_gate(client):
    cid = "CLM-2026-0412"
    client.post(f"/api/cases/{cid}/analyze")
    r = client.post(f"/api/cases/{cid}/approve", json={"approver": "reviewer", "comment": ""})
    assert r.status_code == 200
    assert r.json()["auto_eligible"] is True


def test_audit_records_and_verifies(client):
    cid = "CLM-2026-0417"
    client.post(f"/api/cases/{cid}/analyze", json={"actor": "alice"})
    client.post(f"/api/cases/{cid}/approve", json={"approver": "bob", "comment": "ok"})
    entries = client.get("/api/audit").json()["entries"]
    actions = [e["action"] for e in entries]
    assert "analyze" in actions and "decision_approved" in actions
    assert client.get("/api/audit/verify").json()["chain_valid"] is True


def test_dashboard_metrics_and_assumptions(client):
    base = client.post("/api/ops", json={}).json()
    assert base["roi"]["monthly_gross_saving"] > 0
    assert base["assumptions_label"]["en"].startswith("SIMULATED")
    cheap = client.post("/api/ops", json={"implementation_cost": 1}).json()
    assert cheap["roi"]["payback_months"] < base["roi"]["payback_months"]
    invalid = client.post("/api/ops", json={"stage_time_reduction": {"intake": 1.5}})
    assert invalid.status_code == 422


def test_scenarios_endpoint(client):
    scenarios = client.get("/api/scenarios").json()
    names = {s["scenario"] for s in scenarios}
    assert {"motor_insurance", "service_complaints"} <= names


def test_static_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Enterprise Decision Intelligence" in r.content or b"decision" in r.content.lower()


def test_spa_assets_exist():
    from pathlib import Path
    web = Path(__file__).resolve().parent.parent.parent / "web"
    assert (web / "index.html").exists()
    assert (web / "css" / "app.css").exists()
    assert (web / "js" / "app.js").exists()
