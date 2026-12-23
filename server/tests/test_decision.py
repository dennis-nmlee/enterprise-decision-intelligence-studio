"""Decision-layer tests: scoring, payout maths, thresholds, human gates."""
import pytest

from app.engine.decision import decide


def test_flagship_case_investigates(analysis_of, complex_case):
    a = analysis_of("CLM-2026-0417")
    d = a.decision
    assert d.action == "investigate"
    assert d.fraud_score == 100.0
    # Payout = min(quotes 42800, 31500) - deductible 1000
    assert d.payout == pytest.approx(30500.0)
    assert d.requires_human_approval is True
    fired = {r.rule_id for r in d.rules_fired}
    assert "quote_conflict" in fired
    assert "missing_police_report" in fired


def test_payout_calculation_shown_in_steps(analysis_of):
    a = analysis_of("CLM-2026-0417")
    calcs = {c.formula: c.result for c in a.decision.calculations}
    assert "payout = max(0, capped - deductible)" in calcs
    assert "30,500 CNY" in calcs["payout = max(0, capped - deductible)"]


def test_simple_case_auto_approves(analysis_of):
    a = analysis_of("CLM-2026-0412")
    d = a.decision
    assert d.action == "approve_payout"
    assert d.fraud_score == 0
    assert d.payout == pytest.approx(3800.0)  # 4800 - 1000 deductible
    assert d.requires_human_approval is False


def test_complaint_case_escalates(analysis_of):
    a = analysis_of("CMP-2026-0231")
    d = a.decision
    assert d.action == "escalate"
    assert d.fraud_score == 80.0
    assert d.requires_human_approval is True


def test_threshold_change_flips_decision(analysis_of, fresh_store, complex_case):
    """Business owner raises the investigation threshold -> auto-approve path."""
    rules = fresh_store.get_rules("motor_insurance")
    rules["thresholds"]["investigate_score"] = 150
    a = analysis_of("CLM-2026-0417")
    # With no threshold breach, missing documents block settlement instead.
    assert a.decision.action == "request_documents"


def test_deductible_zero_edge(fresh_store, simple_case):
    rules = fresh_store.get_rules("motor_insurance")
    rules["coverage"]["deductible"] = 0
    from app.agents.orchestrator import run_analysis
    from app.providers.simulated import SimulatedProvider
    from app.engine.dashboard import load_ops
    a = run_analysis(simple_case, rules, load_ops(), SimulatedProvider())
    assert a.decision.payout == pytest.approx(4800.0)


def test_payout_never_exceeds_limit(fresh_store, complex_case):
    rules = fresh_store.get_rules("motor_insurance")
    rules["coverage"]["limit"] = 10000
    from app.agents.orchestrator import run_analysis
    from app.providers.simulated import SimulatedProvider
    from app.engine.dashboard import load_ops
    a = run_analysis(complex_case, rules, load_ops(), SimulatedProvider())
    assert a.decision.payout == pytest.approx(9000.0)  # 10000 - 1000


def test_decision_lists_reasons_and_rules(analysis_of):
    a = analysis_of("CLM-2026-0417")
    assert a.decision.reasons, "decision must explain itself"
    assert all(r.en and r.zh for r in a.decision.reasons)
    assert a.decision.next_steps
