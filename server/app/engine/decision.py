"""Deterministic decision layer: risk scoring, calculations, recommendation.

All monetary numbers are computed here in plain Python - never by a language
model. The decision records every rule that fired, every calculation input
and whether a human must approve before execution.
"""
from __future__ import annotations

import re

from ..core.models import Bilingual, Calculation, Case, Decision, Fact, Finding, RuleFired

ACTIONS = {
    "approve_payout": Bilingual(en="Approve payout (straight-through)", zh="批准赔付（直通处理）"),
    "approve_compensation": Bilingual(en="Approve compensation and retry refund", zh="批准补偿并重试退款"),
    "investigate": Bilingual(en="Escalate to investigation", zh="升级进入调查"),
    "request_documents": Bilingual(en="Request missing documents", zh="补齐缺失材料"),
    "escalate": Bilingual(en="Escalate to senior handler", zh="升级至资深处理人"),
    "reject": Bilingual(en="Reject claim", zh="拒绝赔付"),
    "monitor": Bilingual(en="Monitor", zh="持续观察"),
}


def _risk_indicators(rules: dict) -> list[dict]:
    return rules.get("fraud_indicators", rules.get("risk_indicators", []))


def compute_risk_score(findings: list[Finding], rules: dict) -> tuple[float, list[RuleFired]]:
    """Deterministic weighted scoring from indicator tags on agent findings."""
    weights = {ind["id"]: ind for ind in _risk_indicators(rules)}
    fired: dict[str, float] = {}
    for f in findings:
        for tag in f.tags:
            if tag in weights and tag not in fired:
                fired[tag] = float(weights[tag]["weight"])
    rules_fired = [
        RuleFired(rule_id=tag,
                  description=Bilingual(en=weights[tag]["text"]["en"] if isinstance(weights[tag]["text"], dict) else str(weights[tag]["text"]),
                                        zh=weights[tag]["text"]["zh"] if isinstance(weights[tag]["text"], dict) else str(weights[tag]["text"])),
                  outcome="risk_weight")
        for tag in fired
    ]
    return min(100.0, sum(fired.values())), rules_fired


def _numeric(facts: list[Fact], label: str) -> list[float]:
    return [float(f.value.replace(",", "")) for f in facts
            if f.label == label and re.match(r"^[\d,]+(?:\.\d+)?$", f.value)]


def decide(case: Case, facts: list[Fact], findings: list[Finding], rules: dict) -> Decision:
    if case.scenario == "service_complaints":
        return _decide_complaint(case, facts, findings, rules)
    return _decide_motor(case, facts, findings, rules)


def _decide_motor(case: Case, facts: list[Fact], findings: list[Finding], rules: dict) -> Decision:
    th = rules.get("thresholds", {})
    cov = rules.get("coverage", {})
    deductible = float(cov.get("deductible", 0))
    limit = float(cov.get("limit", 0))
    auto_max = float(th.get("auto_approve_max", 5000))
    investigate_at = float(th.get("investigate_score", 45))

    quotes = _numeric(facts, "repair_cost") or _numeric(facts, "claim_amount")
    base = min(quotes) if quotes else 0.0
    capped = min(base, limit)
    payout = max(0.0, capped - deductible)

    score, rules_fired = compute_risk_score(findings, rules)
    missing = [f for f in findings if f.agent == "document" and "missing_evidence" in f.tags]
    high = [f for f in findings if f.severity == "high"]

    reasons: list[Bilingual] = []
    if not quotes:
        action = "request_documents"
        reasons.append(Bilingual(en="No eligible repair amount. Request a trusted quote.",
                                 zh="没有可用维修金额，请补充可信报价。"))
    elif score >= investigate_at:
        action = "investigate"
        reasons.append(Bilingual(
            en=f"Risk score {score:.0f} >= investigation threshold {investigate_at:.0f} (configured rule).",
            zh=f"风险评分 {score:.0f} ≥ 调查阈值 {investigate_at:.0f}（已配置规则）。"))
    elif missing:
        action = "request_documents"
        reasons.append(Bilingual(
            en=f"{len(missing)} required document(s) missing; settlement is blocked until provided.",
            zh=f"缺少 {len(missing)} 项必要材料；补齐前暂缓赔付。"))
    else:
        action = "approve_payout"
        reasons.append(Bilingual(
            en=f"Risk score {score:.0f} below threshold and documents complete.",
            zh=f"风险评分 {score:.0f} 低于阈值且材料齐全。"))

    requires_human = payout > auto_max or action != "approve_payout" or bool(high)
    if payout > auto_max:
        reasons.append(Bilingual(
            en=f"Estimated payout {payout:,.0f} CNY exceeds auto-approval limit {auto_max:,.0f} CNY.",
            zh=f"预估赔付 {payout:,.0f} 元超过自动审批上限 {auto_max:,.0f} 元。"))
    if high:
        reasons.append(Bilingual(
            en=f"{len(high)} high-severity finding(s) require human confirmation.",
            zh=f"{len(high)} 项高严重度发现需要人工确认。"))

    calculations = [
        Calculation(label=Bilingual(en="Settlement base (lowest quote, evidence-capped)", zh="赔付基数（最低报价，受证据约束）"),
                    formula="base = min(verified_or_inferred_quotes)",
                    inputs={"quotes_cny": quotes}, result=f"{base:,.0f} CNY"),
        Calculation(label=Bilingual(en="Coverage cap applied", zh="适用保额上限"),
                    formula="capped = min(base, limit)",
                    inputs={"limit_cny": limit}, result=f"{capped:,.0f} CNY"),
        Calculation(label=Bilingual(en="Final payout after deductible", zh="扣除免赔额后应赔金额"),
                    formula="payout = max(0, capped - deductible)",
                    inputs={"deductible_cny": deductible}, result=f"{payout:,.0f} CNY"),
    ]

    next_steps = [
        Bilingual(en="Obtain the police/traffic accident report directly from the authority.",
                  zh="直接从事故处理机关调取交警事故认定书。"),
        Bilingual(en="Reconcile the two repair quotes line by line; require the claimant to justify the higher scope.",
                  zh="逐项核对两份维修报价；要求索赔人说明高额报价的合理性。"),
        Bilingual(en="Schedule a post-repair inspection and obtain pre-repair photographs or dashcam footage.",
                  zh="安排修复后查验，并补充维修前照片或行车记录仪视频。"),
    ]

    if action == "approve_payout":
        next_steps = [Bilingual(en="Confirm the rule inputs and record this simulated recommendation.",
                                zh="核对规则输入，记录模拟建议。")]
    elif not quotes:
        next_steps = [Bilingual(en="Request and verify a repair quote.", zh="索取并核实维修报价。")]

    return Decision(
        action=action, action_text=ACTIONS[action], payout=payout, currency="CNY",
        fraud_score=score, requires_human_approval=requires_human,
        reasons=reasons, rules_fired=rules_fired, calculations=calculations,
        next_steps=next_steps)


def _decide_complaint(case: Case, facts: list[Finding] | list[Fact], findings: list[Finding],
                      rules: dict) -> Decision:
    th = rules.get("thresholds", {})
    comp = rules.get("compensation", {})
    coupon = float(comp.get("sla_breach_coupon", 0))
    auto_max = float(th.get("auto_compensate_max", 300))
    refund_retry = _numeric(facts, "refund_amount") or _numeric(facts, "order_amount")

    score, rules_fired = compute_risk_score(findings, rules)
    regulator = any("regulator_mention" in f.tags for f in findings)

    action = "escalate" if (regulator or score >= 60) else "approve_compensation"
    reasons = [Bilingual(
        en=f"Risk score {score:.0f}/100 from {len(rules_fired)} matched indicators (configured weights).",
        zh=f"依据已配置权重匹配 {len(rules_fired)} 项指标，风险评分 {score:.0f}/100。")]
    if regulator:
        reasons.append(Bilingual(
            en="Regulator/social escalation risk: senior handler sign-off required within 24 hours.",
            zh="存在监管/舆情升级风险：须在 24 小时内由资深处理人签核。"))
    if refund_retry:
        reasons.append(Bilingual(
            en=f"Refund of {refund_retry[0]:,.0f} CNY failed at the gateway and must be retried with customer notification.",
            zh=f"金额 {refund_retry[0]:,.0f} 元的退款在网关侧失败，必须重试并通知客户。"))

    calculations = [
        Calculation(label=Bilingual(en="SLA-breach goodwill coupon (policy amount)", zh="超时补偿券（规则金额）"),
                    formula="coupon = rules.compensation.sla_breach_coupon",
                    inputs={"auto_compensate_max_cny": auto_max}, result=f"{coupon:,.0f} CNY"),
        Calculation(label=Bilingual(en="Refund retry obligation", zh="退款重试义务"),
                    formula=f"retry within {comp.get('refund_retry_hours', 24)}h of failure detection",
                    inputs={"failed_amount_cny": refund_retry[0] if refund_retry else 0},
                    result=f"{refund_retry[0]:,.0f} CNY" if refund_retry else "n/a"),
    ]
    next_steps = [
        Bilingual(en="Retry refund REF-99213 today and send the customer an SMS with the confirmed date.",
                  zh="当日重试退款 REF-99213，并向客户发送含确认到账日期的短信。"),
        Bilingual(en="Issue the SLA-breach coupon and record the gesture in the CRM case.",
                  zh="发放超时补偿券，并在 CRM 工单中记录该补救措施。"),
        Bilingual(en="Recover the damage cost from the carrier under the admitted liability claim.",
                  zh="依据承运商已承认的责任向其追偿损失。"),
        Bilingual(en="Configure an automatic gateway-failure alert to prevent recurrence.",
                  zh="配置网关失败自动告警，防止同类问题再次发生。"),
    ]
    requires_human = action == "escalate" or coupon > auto_max or any(
        f.severity == "high" or "missing_evidence" in f.tags for f in findings
    )
    return Decision(
        action=action, action_text=ACTIONS[action], payout=coupon, currency="CNY",
        fraud_score=score, requires_human_approval=requires_human,
        reasons=reasons, rules_fired=rules_fired, calculations=calculations,
        next_steps=next_steps)
