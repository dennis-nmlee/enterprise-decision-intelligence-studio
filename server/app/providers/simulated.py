"""Deterministic offline provider.

Narrations are assembled from the actual analysis content (findings,
decision, scores) via bilingual templates - not random text. This makes the
offline demo honest: the words describe the same computed facts, and every
string is labelled as a simulated AI output.
"""
from __future__ import annotations

from ..core.models import Analysis, Case
from ..core.models import Decision


class SimulatedProvider:
    name = "simulated-offline"
    simulated = True

    def complete(self, system: str, user: str) -> str:
        raise RuntimeError("SimulatedProvider does not provide raw completion; use narrate().")

    def narrate(self, case: Case, analysis: Analysis) -> dict[str, str]:
        decision: Decision | None = analysis.decision
        n_findings = len(analysis.findings)
        high = [f for f in analysis.findings if f.severity == "high"]
        n_missing = len(analysis.missing_documents)
        n_quarantine = len({q.doc_id for q in analysis.quarantine})
        fraud = round(decision.fraud_score) if decision else 0
        action = decision.action if decision else "monitor"
        en = (
            f"SIMULATED AI SUMMARY - Case {case.id}: analysis of {len(case.documents)} "
            f"documents produced {n_findings} findings ({len(high)} high severity), "
            f"{n_missing} missing required documents and {n_quarantine} quarantined "
            f"suspicious content items. Risk score {fraud}/100. "
        )
        zh = (
            f"【模拟 AI 摘要】案件 {case.id}：对 {len(case.documents)} 份材料完成分析，"
            f"产生 {n_findings} 项发现（其中高严重度 {len(high)} 项），"
            f"缺失必要材料 {n_missing} 项，隔离可疑内容 {n_quarantine} 项。"
            f"风险评分 {fraud}/100。"
        )
        if decision:
            en += f"Recommended action: {decision.action.replace('_', ' ')}"
            zh += f"建议动作：{decision.action_text.zh or decision.action}"
        return {"en": en, "zh": zh}
