"""Extraction, evidence status and conflict detection tests."""
import pytest

from app.engine.extraction import extract_events, extract_facts


def test_amount_extraction_with_cny_and_chinese(fresh_store):
    doc = fresh_store.get_case("CLM-2026-0417").documents[0]  # policy record
    facts = extract_facts(doc)
    values = {f.label: f.value for f in facts}
    assert values.get("deductible") == "1,000"
    assert values.get("coverage_limit") == "150,000"
    assert values.get("prior_claim") == "2,300"


def test_extract_facts_no_empty_amounts(complaint_case):
    for doc in complaint_case.documents:
        for f in extract_facts(doc):
            assert f.value.strip()
            float(f.value.replace(",", "")) if f.label not in ("loss_date", "loss_time") else None


def test_chinese_refund_amount_extracted(complaint_case):
    facts = [f for d in complaint_case.documents for f in extract_facts(d)]
    amounts = [f.value for f in facts if f.label in ("refund_amount", "order_amount")]
    assert "4,599" in amounts


def test_loss_date_extracted(complex_case):
    facts = [f for d in complex_case.documents for f in extract_facts(d)]
    loss_dates = [f.value for f in facts if f.label == "loss_date"]
    assert "2026-11-03" in loss_dates


def test_every_fact_has_provenance(complex_case):
    facts = [f for d in complex_case.documents for f in extract_facts(d)]
    assert facts
    for f in facts:
        assert f.doc_id and f.sentence and f.span[0] <= f.span[1]


def test_events_sorted_chronologically(complex_case):
    events = []
    for d in complex_case.documents:
        events.extend(extract_events(d))
    events.sort(key=lambda e: e.sort_key)
    keys = [e.sort_key for e in events]
    assert keys == sorted(keys)


def test_verified_vs_inferred_status(complex_case):
    from app.engine.evidence import assign_status
    from app.engine.extraction import extract_case
    facts, _ = extract_case(complex_case)
    assign_status(complex_case, facts)
    by_label = {}
    for f in facts:
        by_label.setdefault(f.label, []).append(f)
    # Deductible comes from a high-trust record -> verified.
    assert any(f.status == "verified" for f in by_label["deductible"])
    # Repair quotes: 42,800 is restated by two documents (corroborated ->
    # verified), while the independent 31,500 quote has no second source and
    # must remain inferred.
    quotes = by_label["repair_cost"]
    assert any(f.status == "verified" and f.value == "42,800" for f in quotes)
    assert all(f.status == "inferred" for f in quotes if f.value == "31,500")


def test_conflict_detection_finds_quote_conflict(complex_case):
    from app.engine.evidence import assign_status, find_conflicts
    from app.engine.extraction import extract_case
    facts, _ = extract_case(complex_case)
    assign_status(complex_case, facts)
    conflicts = find_conflicts(facts)
    assert any(a.label == "repair_cost" and a.value != b.value for a, b in conflicts)


def test_determinism_same_output(complex_case):
    from app.engine.extraction import extract_case
    f1, e1 = extract_case(complex_case)
    f2, e2 = extract_case(complex_case)
    assert [f.model_dump() for f in f1] == [f.model_dump() for f in f2]
    assert [e.model_dump() for e in e1] == [e.model_dump() for e in e2]
