"""Agent orchestration pipeline.

run_analysis(case, rules, ops, provider) executes:
1. security scan of untrusted documents (quarantine)
2. deterministic fact & event extraction
3. evidence status assignment
4. four deterministic checks in order
5. deterministic decision layer
6. provider narration (simulated or live)

The provider is used for narration only; findings, scores and monetary
calculations never depend on an LLM.
"""
from __future__ import annotations

from ..agents import agents as A
from ..core.models import Analysis, Bilingual, Case
from ..engine import decision as D
from ..engine.evidence import assign_status, find_conflicts
from ..engine.extraction import extract_case, now_iso
from ..security.injection import scan_document
from ..providers.simulated import SimulatedProvider


def _open_questions(case: Case, findings: list) -> list[Bilingual]:
    questions: list[Bilingual] = []
    low = "\n".join(d.content.lower() for d in case.documents)
    if "dashcam" in low and "no response" in low:
        questions.append(Bilingual(
            en="Did the claimant provide the requested dashcam footage?",
            zh="索赔人是否已提供所索取的行车记录仪视频？"))
    if "police" in low and "to follow" in low:
        questions.append(Bilingual(
            en="When will the police report be submitted, and does it confirm the stated location?",
            zh="事故认定书何时提交？其中记载地点是否与陈述一致？"))
    if case.scenario == "service_complaints":
        questions.append(Bilingual(
            en="Why did the payment gateway not trigger an automatic retry or alert on failure?",
            zh="支付网关失败时为何未触发自动重试或告警？"))
        questions.append(Bilingual(
            en="Was the customer informed of the refund failure on 2026-11-12?",
            zh="2026-11-12 退款失败时是否通知了客户？"))
    for f in findings:
        if f.agent == "document" and "missing_evidence" in f.tags:
            questions.append(Bilingual(
                en=f"Unresolved: {f.title.en}", zh=f"待解决：{f.title.zh}"))
    return questions[:8]


def run_analysis(case: Case, rules: dict, ops: dict, provider) -> Analysis:
    # Keep quarantined originals for review only. No extractor, completeness
    # test, scoring input or question generator may use their content.
    original = case
    quarantine = [q for d in case.documents for q in scan_document(d)]
    blocked = {q.doc_id for q in quarantine}
    case = original.model_copy(update={
        "documents": [d for d in original.documents if d.id not in blocked],
    })

    # 2-3. Extraction and evidence status
    facts, events = extract_case(case)
    assign_status(case, facts)
    # Untrusted, non-quarantined messages can raise a concern, but cannot
    # supply an amount to pay. Keep them visible to the human reviewer.
    eligible_ids = {d.id for d in case.documents if d.trust != "untrusted"}
    monetary_facts = [f for f in facts if f.doc_id in eligible_ids]

    # 4. Agents (order matters: compliance needs a decision preview)
    doc_run = A.run_document_agent(case, rules, original)
    inv_run = A.run_investigator_agent(case, facts, events, rules)
    proc_run = A.run_process_agent(case, rules, ops)

    provisional = D.decide(case, monetary_facts, doc_run.findings + inv_run.findings, rules)
    cmp_run = A.run_compliance_agent(case, rules, {
        "payout": provisional.payout or 0.0,
    })

    # 5. Final decision over the full finding set
    all_findings = doc_run.findings + inv_run.findings + proc_run.findings + cmp_run.findings
    decision = D.decide(case, monetary_facts, all_findings, rules)

    missing_docs = [
        Bilingual(en=f.title.en, zh=f.title.zh)
        for f in doc_run.findings if "missing_evidence" in f.tags
    ]
    open_questions = _open_questions(case, all_findings)

    analysis = Analysis(
        case_id=case.id, generated_at=now_iso(),
        facts=facts, timeline=events, findings=all_findings,
        quarantine=quarantine,
        open_questions=open_questions, missing_documents=missing_docs,
        agent_runs=[doc_run, inv_run, proc_run, cmp_run],
        decision=decision,
        rule_version=rules.get("version", 0),
    )
    if provider.simulated:
        narrative = provider.narrate(original, analysis)
    else:
        # One live attempt. Protect deterministic output even if an adapter
        # mutates its arguments before raising. No raw response/error echo.
        try:
            narrative = provider.narrate(case.model_copy(deep=True), analysis.model_copy(deep=True))
            if (not isinstance(narrative, dict) or set(narrative) != {"en", "zh"} or
                    not all(isinstance(v, str) and 0 < len(v.strip()) <= 1200 for v in narrative.values())):
                raise ValueError("Invalid bilingual narration")
            analysis.provider_mode = "live"
            doc_run.simulated = False
        except Exception:
            analysis.provider_fallback = True
            narrative = SimulatedProvider().narrate(original, analysis)
            narrative["en"] = "Live narration unavailable. " + narrative["en"]
            narrative["zh"] = "实时摘要不可用，已切换为离线演示。" + narrative["zh"]
    doc_run.narrative = Bilingual(**narrative)
    # Flag conflicting timeline events for the UI.
    conflict_pairs = find_conflicts(facts)
    conflict_doc_ids = {f.doc_id for pair in conflict_pairs for f in pair}
    for e in analysis.timeline:
        if e.doc_id in conflict_doc_ids and e.kind == "event":
            e.conflict = True
    return analysis


def evidence_graph_payload(case: Case, analysis: Analysis) -> dict:
    from ..engine.evidence import build_evidence_graph
    return build_evidence_graph(case, analysis)


def conflict_summary(facts) -> list[dict]:
    return [
        {"label": a.label, "values": [a.value, b.value], "docs": [a.doc_id, b.doc_id]}
        for a, b in find_conflicts(facts)
    ]
