"""Evidence layer: assigns verification status to facts and builds the
evidence graph (documents -> facts -> findings) consumed by the UI.

Status rules (deterministic, explainable):
- verified   : stated in a high-trust structured record, OR corroborated
               by >= 2 independent documents with the same value.
- inferred   : stated once in a medium/untrusted source.
- unknown    : open question - expected evidence not present.
"""
from __future__ import annotations

from ..core.models import Analysis, Case, Fact

# Labels where two sources may legitimately differ (quotes) vs must agree.
QUOTE_LABELS = {"repair_cost"}


def assign_status(case: Case, facts: list[Fact]) -> None:
    by_label: dict[str, list[Fact]] = {}
    for f in facts:
        by_label.setdefault(f.label, []).append(f)
    trust = {d.id: d.trust for d in case.documents}
    for f in facts:
        if trust.get(f.doc_id) == "high":
            f.status = "verified"
            f.confidence = max(f.confidence, 0.95)
            continue
        peers = by_label.get(f.label, [])
        same_value = [p for p in peers if p.value == f.value and p.doc_id != f.doc_id]
        independent = [p for p in same_value if trust.get(p.doc_id) != "untrusted"]
        if independent:
            f.status = "verified"
            f.confidence = max(f.confidence, 0.85)
        else:
            f.status = "inferred"


def find_conflicts(facts: list[Fact]) -> list[tuple[Fact, Fact]]:
    """Pairs of facts with the same label but different values."""
    conflicts: list[tuple[Fact, Fact]] = []
    by_label: dict[str, list[Fact]] = {}
    for f in facts:
        by_label.setdefault(f.label, []).append(f)
    for label, group in by_label.items():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if a.value != b.value:
                    conflicts.append((a, b))
    return conflicts


def build_evidence_graph(case: Case, analysis: Analysis) -> dict:
    """Serialisable graph: docs -> facts -> findings (with statuses)."""
    doc_index = {d.id: d for d in case.documents}
    nodes: list[dict] = []
    links: list[dict] = []
    for d in case.documents:
        nodes.append({
            "id": d.id, "type": "document", "label": d.filename,
            "title": d.title.model_dump(), "trust": d.trust, "kind": d.kind,
        })
    for f in analysis.facts:
        nodes.append({
            "id": f.id, "type": "fact", "label": f.label,
            "label_text": f.label_text.model_dump(), "value": f.value,
            "status": f.status, "confidence": f.confidence,
        })
        links.append({"source": f.doc_id, "target": f.id, "type": "states"})
    for finding in analysis.findings:
        nodes.append({
            "id": finding.id, "type": "finding", "agent": finding.agent,
            "label": finding.title.en, "severity": finding.severity,
            "title": finding.title.model_dump(),
        })
        for ev in finding.evidence_ids:
            links.append({"source": ev, "target": finding.id, "type": "supports"})
    return {"nodes": nodes, "links": links, "doc_kinds": sorted({d.kind for d in case.documents})}
