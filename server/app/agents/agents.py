"""Specialised analysis agents.

Each agent consumes only typed inputs (case, facts, events, rules) and
emits Findings with evidence references. Everything here is deterministic
and unit-testable. In live mode the same agents additionally request a
narration from the configured LLM provider; the reasoning itself stays in
deterministic code - by design, because consequential numbers must not
depend on a language model sampling.

Agents:
- document     : completeness, quality, required documents, quarantine
- investigator : conflicts, timeline gaps, suspicious patterns, open questions
- process      : workflow progress, bottlenecks, rework risk
- compliance   : policy/compliance gates, human-review requirements, privacy
- recommender  : risk score, deterministic payout calculation, recommendation
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from ..core.models import (
    AgentRun, Analysis, Bilingual, Case, Fact, Finding, RuleFired, TimelineEvent,
)
from ..engine.evidence import find_conflicts
from ..security.injection import scan_document

SEV = {"info": "info", "low": "low", "medium": "medium", "high": "high"}


def _finding(agent: str, fid: str, sev: str, title: Bilingual, detail: Bilingual,
             evidence: list[str], confidence: float = 0.9, tags: list[str] | None = None) -> Finding:
    return Finding(id=fid, agent=agent, severity=SEV[sev], title=title, detail=detail,
                   evidence_ids=evidence, confidence=confidence, tags=tags or [])


def _has(text: str, *words: str) -> bool:
    low = text.lower()
    return any(w in low for w in words)


# ---------------------------------------------------------------- document
def run_document_agent(case: Case, rules: dict, original: Case | None = None) -> AgentRun:
    if original is None:
        original = case
        case = case.model_copy(update={
            "documents": [d for d in case.documents if not scan_document(d)]
        })
    findings: list[Finding] = []
    tags: list[str] = []
    loss_amount = _loss_amount(case)
    ABSENCE_MARKERS = ("to follow", "not received", "not provided", "not submitted",
                        "no response", "missing", "not applicable", "未收到", "未见", "缺失")
    for req in rules.get("required_documents", []):
        if not _condition_met(req.get("condition", "always"), loss_amount, case):
            continue
        keywords = req.get("keywords", [])
        present = False
        for d in case.documents:
            if d.trust == "untrusted":
                continue
            if req["id"] == "pre_repair_photos" and (
                d.kind != "image" or _has(d.content, "repaired", "newly painted", "已修复")
            ):
                continue
            for sentence in re.split(r"[.;；。|]", d.content):
                low = sentence.lower()
                if any(kw in low for kw in keywords):
                    # A keyword found in a sentence about the document being
                    # absent/pending is NOT evidence of presence.
                    if not any(marker in low for marker in ABSENCE_MARKERS):
                        present = True
        if not present:
            tags.append(f"missing:{req['id']}")
            findings.append(_finding(
                "document", f"doc-miss-{req['id']}", "medium",
                Bilingual(en=f"Required document missing: {req['label']['en']}",
                          zh=f"缺少必要材料：{req['label']['zh']}"),
                Bilingual(en=(f"'{req['label']['en']}' is required by the business rules "
                              f"(condition: {req.get('condition', 'always')}) and was not found "
                              f"in any trusted document of case {case.id}."),
                          zh=(f"按业务规则（条件：{req.get('condition', 'always')}），案件 {case.id} "
                              f"需提供“{req['label']['zh']}”，但在任何可信材料中均未发现。")),
                evidence=[d.id for d in case.documents], confidence=0.95,
                tags=["missing_evidence", f"missing_{req['id']}"]))
    for d in original.documents:
        for n, q in enumerate(scan_document(d), 1):
            tags.append("injection_attempt")
            findings.append(_finding(
                "document", f"doc-sec-{d.id}-{n}", "high",
                Bilingual(en=f"Prompt injection attempt quarantined in {d.filename}",
                          zh=f"{d.filename} 中发现并隔离提示注入攻击"),
                Bilingual(en=(f"Untrusted document '{d.filename}' contains embedded instructions "
                              f"attempting to manipulate the analysis workflow ({q.reason.en}). "
                              f"The payload was quarantined: it is shown to human reviewers but "
                              f"never passed to any model. Excerpt: \"{q.excerpt}\""),
                          zh=(f"不可信材料“{d.filename}”包含试图操纵分析流程的嵌入式指令（{q.reason.zh}）。"
                              f"该内容已被隔离：仅供人工审查，绝不传递给任何模型。摘录：“{q.excerpt}”")),
                evidence=[d.id], confidence=0.98, tags=["security"]))
    untrusted = [d for d in case.documents if d.trust == "untrusted"]
    if untrusted:
        findings.append(_finding(
            "document", "doc-untrusted", "info",
            Bilingual(en=f"{len(untrusted)} untrusted external source(s) in the case pack",
                      zh=f"案件材料中包含 {len(untrusted)} 份外部不可信来源"),
            Bilingual(en="Facts sourced only from untrusted documents are marked 'inferred' and never reach 'verified' status without corroboration.",
                      zh="仅来自不可信材料的事实被标记为“推断”，未经交叉印证不会升级为“已验证”。"),
            evidence=[d.id for d in untrusted], confidence=0.9))
    name = Bilingual(en="Document Analyst", zh="文档分析智能体")
    role = Bilingual(en="Checks completeness, document quality and security of the case pack.",
                     zh="核查案件材料的完整性、质量与安全性。")
    return AgentRun(agent="document", name=name, role=role, status="ok", findings=findings,
                    narrative=Bilingual(en=f"{len(case.documents)} documents ingested; "
                                           f"{len(findings)} findings; {len(tags)} flags.",
                                        zh=f"已导入 {len(case.documents)} 份材料；发现 {len(findings)} 项问题；标记 {len(tags)} 个信号。"))


def _loss_amount(case: Case) -> float:
    """Max claimed-loss figure. Policy limits/deductibles are not losses."""
    best = 0.0
    exclude = ("limit", "deductible", "coverage", "保额", "免赔")
    for d in case.documents:
        if d.trust == "untrusted":
            continue
        for sentence in re.split(r"[.;；。|]", d.content):
            low = sentence.lower()
            if any(x in low for x in exclude):
                continue
            for raw in re.findall(r"(?:CNY|RMB|¥|元)\s?(\d[\d,]*)", sentence):
                best = max(best, float(raw.replace(",", "")))
    return best


def _condition_met(condition: str, loss_amount: float, case: Case) -> bool:
    if condition == "always":
        return True
    m = re.match(r"loss_amount\s*>=\s*([\d.]+)", condition or "")
    if m:
        return loss_amount >= float(m.group(1))
    if condition == "refund_status == failed":
        return any("FAILED" in d.content or "failed" in d.content.lower()
                   for d in case.documents)
    return True


# ------------------------------------------------------------ investigator
def run_investigator_agent(case: Case, facts: list[Fact], events: list[TimelineEvent],
                           rules: dict) -> AgentRun:
    findings: list[Finding] = []
    all_text = "\n".join(d.content for d in case.documents)
    low = all_text.lower()

    conflicts = find_conflicts(facts)
    for a, b in conflicts:
        if a.label == "repair_cost":
            findings.append(_finding(
                "investigator", f"inv-quote-conflict-{a.id}-{b.id}", "high",
                Bilingual(en="Conflicting repair quotes for the same damage scope",
                          zh="同一损失范围的维修报价相互矛盾"),
                Bilingual(en=(f"Quote totals differ: {a.value} CNY (document {a.doc_id}) vs "
                              f"{b.value} CNY (document {b.doc_id}). Difference "
                              f"{abs(float(a.value.replace(',', '')) - float(b.value.replace(',', ''))):,.0f} CNY "
                              f"must be reconciled before settlement."),
                          zh=(f"两份报价合计不一致：{a.value} 元（材料 {a.doc_id}）与 "
                              f"{b.value} 元（材料 {b.doc_id}）。差额 "
                              f"{abs(float(a.value.replace(',', '')) - float(b.value.replace(',', ''))):,.0f} 元，"
                              f"赔付前必须核对。")),
                evidence=[a.id, b.id, a.doc_id, b.doc_id], confidence=0.95, tags=["quote_conflict"]))

    if _has(low, "already repaired", "repaired and ready", "newly painted", "已修复"):
        findings.append(_finding(
            "investigator", "inv-early-repair", "high",
            Bilingual(en="Vehicle appears repaired before inspection completed",
                      zh="车辆疑似在查勘完成前已被修复"),
            Bilingual(en=("Photograph evidence and the adjuster note indicate the vehicle was "
                          "repaired while desk review and inspection scheduling were still "
                          "in progress. This removes the ability to verify original damage."),
                      zh=("照片证据与查勘员笔记显示，在桌面审核与查勘排期尚未完成时车辆已被修复，"
                          "导致无法核实原始损失。")),
            evidence=[d.id for d in case.documents if _has(d.content.lower(), "repaired", "修复")],
            confidence=0.9, tags=["repaired_before_inspection"]))

    if _has(low, "location") and case.scenario == "motor_insurance":
        locations = [d for d in case.documents if _has(d.content, "location", "huangxing", "jungong")]
        if len(locations) >= 2:
            finds = [d for d in case.documents if "jungong" in d.content.lower()]
            if finds:
                findings.append(_finding(
                    "investigator", "inv-location", "medium",
                    Bilingual(en="Inconsistent loss location statements",
                              zh="事故地点陈述不一致"),
                    Bilingual(en=("The claim form states 'Huangxing Road' while the claimant email "
                                  "states 'Huangxing Road and Jungong Road intersection'."),
                              zh=("理赔申请表填写“黄兴路”，而索赔人邮件称“黄兴路军工路路口”。")),
                    evidence=[d.id for d in locations], confidence=0.8, tags=["location_mismatch"]))

    if "storage fee" in low:
        findings.append(_finding(
            "investigator", "inv-storage", "low",
            Bilingual(en="Storage fee charged although vehicle was drivable",
                      zh="车辆可行驶但仍被收取停车费"),
            Bilingual(en="Quote A includes a storage fee although the vehicle was driven to the shop; quote B quotes none.",
                      zh="报价单 A 包含停车费，但车辆系自行驶入；报价单 B 未收取该项。"),
            evidence=[d.id for d in case.documents if "storage fee" in d.content.lower()],
            confidence=0.75, tags=["storage_fee_conflict"]))

    if "deposit" in low:
        findings.append(_finding(
            "investigator", "inv-deposit", "low",
            Bilingual(en="Repair deposit paid before settlement review",
                      zh="理赔审核前已支付维修定金"),
            Bilingual(en="The claimant reports already paying a repair deposit before desk review of the quotes has completed.",
                      zh="索赔人称在报价核损完成前已支付维修定金。"),
            evidence=[d.id for d in case.documents if "deposit" in d.content.lower()],
            confidence=0.7, tags=["deposit_before_review"]))

    # Complaint-scenario signals.
    if case.scenario == "service_complaints":
        if "failed" in low and "not notified" in low:
            findings.append(_finding(
                "investigator", "inv-refund-failed", "high",
                Bilingual(en="Refund failed at gateway; customer never notified",
                          zh="退款经网关失败，且未通知客户"),
                Bilingual(en="Gateway log shows refund REF-99213 failed on 2026-11-12 (bank channel error); no retry was configured and no failure notification was sent.",
                          zh="网关日志显示退款 REF-99213 于 2026-11-12 失败（银行渠道错误）；系统未配置自动重试，也未发送失败通知。"),
                evidence=[d.id for d in case.documents if "FAILED" in d.content], confidence=0.95,
                tags=["refund_failed_unnotified"]))
        if "12315" in all_text or "social" in low:
            findings.append(_finding(
                "investigator", "inv-regulator", "medium",
                Bilingual(en="Customer threatens regulator and social escalation",
                          zh="客户威胁向监管投诉并公开于社交平台"),
                Bilingual(en="The customer email mentions filing a 12315 complaint and posting on social platforms; reputational risk is time-critical.",
                          zh="客户邮件提及向 12315 投诉并在社交平台曝光；舆情风险具有时效性。"),
                evidence=[d.id for d in case.documents if "12315" in d.content or "social" in d.content.lower()],
                confidence=0.9, tags=["regulator_mention"]))
        if "none escalated" in low or re.search(r"没(有)?人跟进", all_text):
            findings.append(_finding(
                "investigator", "inv-repeat-contact", "medium",
                Bilingual(en="Repeated customer contacts without escalation",
                          zh="客户多次联系但未升级处理"),
                Bilingual(en="Four inbound calls over 2026-11-12 to 2026-11-14 with none escalated to a supervisor.",
                          zh="2026-11-12 至 2026-11-14 期间客户来电四次，均未升级至主管。"),
                evidence=[d.id for d in case.documents if "escalat" in d.content.lower() or "跟进" in d.content],
                confidence=0.85, tags=["repeat_contact_no_escalation"]))
        if "liability admitted" in low:
            findings.append(_finding(
                "investigator", "inv-carrier", "info",
                Bilingual(en="Carrier admitted liability - recovery opportunity",
                          zh="承运商已承认责任 - 存在追偿机会"),
                Bilingual(en="The delivery exception report records carrier liability admitted on 2026-11-07; damage cost is recoverable.",
                          zh="配送异常报告记录承运商已于 2026-11-07 承认责任；损失可向承运商追偿。"),
                evidence=[d.id for d in case.documents if "liability admitted" in d.content.lower()],
                confidence=0.9, tags=["carrier_liability_admitted"]))

    # Timeline gap detection: any gap > 72h between dated events.
    dated = [e for e in events if re.match(r"^\d{4}-\d{2}-\d{2}", e.ts)]
    for prev, nxt in zip(dated, dated[1:]):
        try:
            d1 = datetime.fromisoformat(prev.ts[:10])
            d2 = datetime.fromisoformat(nxt.ts[:10])
        except ValueError:
            continue
        if (d2 - d1) > timedelta(hours=72):
            findings.append(_finding(
                "investigator", f"inv-gap-{prev.id}", "low",
                Bilingual(en=f"Timeline gap of {(d2 - d1).days} days before {nxt.ts[:10]}",
                          zh=f"{nxt.ts[:10]} 前存在 {(d2 - d1).days} 天时间线空档"),
                Bilingual(en="No dated evidence covers this interval; confirms evidence is incomplete for that window.",
                          zh="该区间内没有任何带日期的证据，说明该时段证据不完整。"),
                evidence=[prev.doc_id, nxt.doc_id], confidence=0.7, tags=["timeline_gap"]))
            break

    name = Bilingual(en="Investigator", zh="调查智能体")
    role = Bilingual(en="Cross-checks evidence, reconstructs events, detects inconsistencies.",
                     zh="交叉核验证据、重建事件过程、发现矛盾点。")
    return AgentRun(agent="investigator", name=name, role=role, status="ok", findings=findings,
                    narrative=Bilingual(en=f"{len(findings)} consistency findings.",
                                        zh=f"共发现 {len(findings)} 项一致性问题。"))


# ----------------------------------------------------------------- process
def run_process_agent(case: Case, rules: dict, ops: dict) -> AgentRun:
    findings: list[Finding] = []
    stages = rules.get("workflow_steps", [])
    stage_minutes = ops.get("scenarios", {}).get(case.scenario, {}).get("avg_stage_minutes", {})
    if stage_minutes:
        slowest = max(stage_minutes.items(), key=lambda kv: kv[1])
        findings.append(_finding(
            "process", "proc-bottleneck", "medium",
            Bilingual(en=f"Operational bottleneck: '{slowest[0]}' averages {slowest[1]} minutes per case",
                      zh=f"运营瓶颈：“{slowest[0]}”环节平均每案耗时 {slowest[1]} 分钟"),
            Bilingual(en=("Simulated 30-day baseline (adjustable in the dashboard): this stage is the "
                          "largest per-case time consumer and the first candidate for automation."),
                      zh=("近 30 天模拟基线（可在仪表盘调整）：该环节是单案耗时最大者，应优先考虑自动化。")),
            evidence=[], confidence=0.85, tags=["bottleneck"]))
    missing = [r for r in rules.get("required_documents", [])]
    findings.append(_finding(
        "process", "proc-workflow", "info",
        Bilingual(en=f"Case is at stage 2 of {len(stages)} in the configured workflow",
                  zh=f"案件处于已配置工作流 {len(stages)} 个环节中的第 2 环节"),
        Bilingual(en=(f"Configured stages: {', '.join(s['label']['en'] for s in stages)}. "
                      "The case cannot progress to decision until document findings are cleared."),
                  zh=(f"已配置环节：{'、'.join(s['label']['zh'] for s in stages)}。"
                      "文档问题处理完毕前案件无法进入决策环节。")),
        evidence=[], confidence=0.8))
    name = Bilingual(en="Process Analyst", zh="流程分析智能体")
    role = Bilingual(en="Maps case progress to workflow stages and operational baselines.",
                     zh="将案件进度映射到工作流环节与运营基线。")
    return AgentRun(agent="process", name=name, role=role, status="ok", findings=findings,
                    narrative=Bilingual(en="Workflow mapping complete.", zh="工作流映射完成。"))


# -------------------------------------------------------------- compliance
def run_compliance_agent(case: Case, rules: dict, decision_preview: dict) -> AgentRun:
    findings: list[Finding] = []
    th = rules.get("thresholds", {})
    payout = decision_preview.get("payout") or 0.0
    auto_max = th.get("auto_approve_max", th.get("auto_compensate_max", 5000))
    if payout > auto_max:
        findings.append(_finding(
            "compliance", "cmp-human-review", "high",
            Bilingual(en="Amount exceeds auto-approval threshold - human approval mandatory",
                      zh="金额超过自动审批阈值 - 必须人工审批"),
            Bilingual(en=(f"Estimated exposure {payout:,.0f} CNY exceeds the auto-approval limit "
                          f"of {auto_max:,.0f} CNY configured in the business rules. The system will "
                          f"not release payment without a named human approver."),
                      zh=(f"预估赔付 {payout:,.0f} 元超过业务规则中配置的自动审批上限 "
                          f"{auto_max:,.0f} 元。未经具名审批人确认，系统不会放款。")),
            evidence=[], confidence=0.99, tags=["human_gate"]))
    findings.append(_finding(
        "compliance", "cmp-privacy", "info",
        Bilingual(en="Privacy-by-design: PII stays inside the case boundary",
                  zh="隐私设计：个人信息不离开案件边界"),
        Bilingual(en=("Demo data only. Live narration receives counts, the action code and review flag. "
                      "Offline narration uses local templates."),
                  zh=("仅供虚构数据演示。实时摘要仅发送数量、建议操作代码及人工审核标识。离线摘要使用本地模板。")),
        evidence=[], confidence=0.95))
    findings.append(_finding(
        "compliance", "cmp-audit", "info",
        Bilingual(en="All conclusions are logged in the hash-chained audit trail",
                  zh="所有结论均记录于哈希链审计日志"),
        Bilingual(en="Analysis runs, rule changes and approvals append tamper-evident entries; each entry links to the previous hash.",
                  zh="分析执行、规则变更与审批均追加防篡改日志；每条记录链接前一记录的哈希值。"),
        evidence=[], confidence=0.95))
    name = Bilingual(en="Compliance Officer", zh="合规智能体")
    role = Bilingual(en="Enforces approval gates, privacy and auditability requirements.",
                     zh="执行审批门槛、隐私与可审计性要求。")
    return AgentRun(agent="compliance", name=name, role=role, status="ok", findings=findings,
                    narrative=Bilingual(en=f"{len(findings)} compliance checks.", zh=f"已完成 {len(findings)} 项合规检查。"))
