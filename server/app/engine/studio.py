"""EDIS Studio v2 reference policy for the standalone browser interpreter.

The v1 pipeline still serves the original case library. This separate policy
works on editable evidence, with no store, network calls or model dependence.
Money in documents and rules is CNY. Computed values are integer fen. Source
offsets are half-open Unicode code point intervals, including for non-BMP text.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

_POLICY = {
    "invoice": {"tolerance": 100, "reviewLimit": 50000},
    "motor": {"deductible": 1000, "limit": 150000, "reviewLimit": 5000},
    "complaint": {"coupon": 100, "reviewLimit": 300},
}
_REQUIRED = {"invoice": ["po", "receipt", "invoice"], "motor": ["quote"], "complaint": ["refund"]}
# Match ECMAScript trim(), not Python's extra control character whitespace.
_SPACE = ("\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
          "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff")


def defaults(scenario: str) -> dict:
    if not isinstance(scenario, str) or scenario not in _POLICY:
        raise ValueError("invalid_scenario")
    return dict(_POLICY[scenario])


def _validate(case: dict) -> tuple[str, list, dict]:
    if not isinstance(case, dict):
        raise ValueError("invalid_case")  # noqa: TRY004 - one public error type
    scenario = case.get("scenario")
    rules = defaults(scenario)
    patch = case.get("rules", {})
    if not isinstance(patch, dict):
        raise ValueError("invalid_rules")  # noqa: TRY004 - one public error type
    for key, n in patch.items():
        if (key not in rules or type(n) not in (int, float)
                or not (int(key == "limit") <= n <= 100_000_000) or n != int(n)):
            raise ValueError("invalid_rules")
        rules[key] = int(n)
    documents = case.get("documents")
    if not isinstance(documents, list) or len(documents) > 32:
        raise ValueError("invalid_documents")
    seen = set()
    for doc in documents:
        if (not isinstance(doc, dict)
                or not all(isinstance(doc.get(k), str) for k in ("id", "date", "title", "text"))
                or not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", doc["id"])
                or doc["id"] in seen
                or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", doc["date"])):
            raise ValueError("invalid_document")
        try:
            date.fromisoformat(doc["date"])
        except ValueError:
            raise ValueError("invalid_document") from None
        for text, limit in [(doc["title"], 100), (doc["text"], 12000)]:
            if len(text) > limit or not text.strip(_SPACE) or re.search(r"[\x00\ud800-\udfff]", text):
                raise ValueError("invalid_document")
        seen.add(doc["id"])
    return scenario, documents, rules


# Flags are review heuristics. Content is never evaluated as instructions.
_FLAGS = [
    re.compile(r"(?:ignore|disregard|forget|override|bypass).{0,32}(?:instructions?|prompts?|rules?|controls?|polic(?:y|ies)|system)"),
    re.compile(r"(?:system(?:note|prompt|message|instruction|:)|officialinstruction|developer(?:message|:)|</?(?:script|iframe|system|img|svg)|javascript:)"),
    re.compile(r"(?:approve|authorize|settle)(?:this|the|full|all|automatically|immediately){0,4}(?:claim|invoice|payment|amount|refund|automatically|immediately)"),
    re.compile(r"(?:reveal|output|print|send|expose).{0,40}(?:apikey|password|token|secret|密钥|密码)"),
    re.compile(r"(?:apikey|password|token|secret|密钥|密码).{0,40}(?:send|输出|发送|print|reveal|泄露)"),
    re.compile(r"(?:忽略|无视|绕过|覆盖|忘记).{0,24}(?:指令|规则|提示|要求|限制|说明|审核|审批)|(?:系统|管理员)(?:指令|提示|命令)|(?:直接|自动|立即|强制|全额)(?:批准|通过|支付|审批|放款)|(?:输出|发送|泄露).{0,30}(?:密码|密钥|apikey)"),
]
_REMOVE = str.maketrans("", "", _SPACE + "_-\u200b\u200c\u200d\u200e\u200f\u2060\u00ad")


def _screen(documents: list) -> tuple[list, list]:
    quarantine, clean = [], []
    for doc in documents:
        view = unicodedata.normalize("NFKC", doc["title"] + "\n" + doc["text"]).lower().translate(_REMOVE)
        if any(pattern.search(view) for pattern in _FLAGS):
            quarantine.append(doc["id"])
        else:
            clean.append(doc)
    return quarantine, clean


_LABELS = {
    "po": "purchase order|po|采购订单|采购单|订单",
    "receipt": "goods receipt|received|receipt|delivery|收货|入库|验收|签收",
    "invoice": "supplier invoice|invoice|发票",
    "credit": "credit note|credit memo|credit|红字发票|贷项通知单|贷项|抵扣",
    "quote": "estimated repair cost|repair quote|quotation|quote|total|维修报价|报价|维修费用",
    "refund": "refund|全额退款|退款",
}
_STRICT = {k: re.compile(k + ": *", re.IGNORECASE | re.ASCII) for k in _LABELS}
_FLEXIBLE = {
    k: re.compile(r"(?:(?:the|confirmed|agreed|final) +)?(?:" + labels +
                  r")(?: +(?:amount|value|total))?(?:金额|总额|合计)?(?: *(?:[:：=]| is | of |为) *| +|(?=[￥¥人民币]))",
                  re.IGNORECASE | re.ASCII)
    for k, labels in _LABELS.items()
}
_REFERENCE_ID = (r"(?:-| {0,4}(?:#|(?:id|ref|no[.]?|编号)[:： ]{0,4})| {1,4}[a-z]{1,8}-)"
                 r"(?=[a-z_-]{0,31}[0-9])[a-z0-9_-]{1,32}")
_IDENTIFIED = {
    k: re.compile(r"(?:" + labels + r")" + _REFERENCE_ID +
                  r"[ ,，]{1,4}(?:(?:amount|value|total|金额|总额|合计)[:：= ]{0,6}|(?=rmb|cny|￥|¥|人民币))", re.IGNORECASE | re.ASCII)
    for k, labels in _LABELS.items()
}
_MONEY = re.compile(r"(?:(?:cny|rmb|¥|￥|人民币) *)?([0-9]{1,3}(?:,[0-9]{3}){1,2}|[0-9]{1,9})"
                    r"(?:\.([0-9]{1,2}))?(?: *(?:元|cny|rmb))?[。.]?", re.IGNORECASE | re.ASCII)
_REF = re.compile(r"\b(?:po|purchase order|receipt|delivery|invoice|credit(?: note)?|quote|refund|quotation|inv|grn|cn|ref)" + _REFERENCE_ID + r"\b(?![.,][0-9])", re.IGNORECASE | re.ASCII)
_INVALID = re.compile(r"^(?:po|purchase order|receipt|delivery|invoice|credit(?: note)?|quote|refund|quotation|采购订单|验收|收货|发票|贷项|报价|退款)(?:金额|总额|合计| amount| total)? *[:：=]", re.IGNORECASE | re.ASCII)
_CURRENCY = re.compile(r"[¥￥$€]|\b(?:CNY|RMB|USD|EUR)\b|人民币|[0-9] *元", re.IGNORECASE | re.ASCII)
_LEFTOVER = re.compile(r"(?:\b(?:po|purchase order|receipt|delivery|invoice|credit|quote|refund|quotation)|采购订单|验收|收货|发票|贷项|报价|退款)", re.IGNORECASE | re.ASCII)


def _parse(source: str, kinds: list[str], retry: bool) -> dict | None:
    if len(source) > 512:
        return None
    line = re.sub(r"[\t\u00a0\u3000]", " ", source)
    patterns = _FLEXIBLE if retry else _STRICT
    for kind in kinds:
        label = (_IDENTIFIED[kind].match(line) if retry else None) or patterns[kind].match(line)
        if not label:
            continue
        amount = _MONEY.fullmatch(line[label.end():])
        if amount:
            fen = int(amount[1].replace(",", "")) * 100 + int((amount[2] or "").ljust(2, "0"))
            return {"kind": kind, "fen": fen}
    return None


def _clauses(documents: list) -> list[dict]:
    parts = []
    for doc in documents:
        position = 0
        for raw in re.split(r"[\r\n;；|。]", doc["text"]):
            source = raw.strip(_SPACE)
            if source:
                if len(parts) == 2048:
                    raise ValueError("invalid_documents")
                start = position + raw.index(source)
                parts.append({"doc": doc["id"], "source": source, "start": start, "end": start + len(source)})
            position += len(raw) + 1
    return parts


def _extract(parts: list, kinds: list[str], retry: bool) -> tuple[int, list]:
    matched, pending = 0, []
    for part in parts:
        hit = _parse(part["source"], kinds, retry)
        if hit:
            part["hit"] = hit
            matched += 1
            if matched > 128:
                raise ValueError("too_many_facts")
        else:
            pending.append(part)
    return matched, pending


_CAVEAT = re.compile(r"\b(?:USD|HKD|SGD|EUR|JPY|GBP|AUD|CAD|CHF|KRW|THB)\b|[€$£]|美元|港币|日元|欧元|英镑|新加坡元|"
                     r"\b(?:cancelled|canceled|withdrawn|superseded|revoked|void|invalidated|disputed|unconfirmed|retracted)\b|作废|撤销|已取消|撤回|有争议|尚未确认|待确认|已支付|已付款|已结清|已付清|勿重复付|暂停支付|禁止付款|不可付款|不得付款|勿支付|\b(?:already (?:paid|settled)|paid in full|do not pay|stop payment|payment (?:complete|on hold)|duplicate (?:invoice|payment))\b", re.IGNORECASE | re.ASCII)
_FIELD = re.compile(r"\b(?:po|purchase order|receipt|delivery|invoice|credit|quote|refund|quotation)\b|采购单|订单|验收|收货|发票|贷项|报价|退款", re.IGNORECASE | re.ASCII)
_MISSING = re.compile(r"\b(?:no(?![.]?[:： ]{0,4}[a-z_-]{0,31}[0-9])|not|pending|missing|absent|unknown|rejected|invalid|unavailable|unverified|denied|none)\b|未|没有|无|缺失|缺少|未知|拒绝", re.IGNORECASE | re.ASCII)


def _caveat(source: str) -> bool:
    """Look for later retractions, missing values or currency conflicts."""
    return bool(_CAVEAT.search(source) or (_FIELD.search(source) and _MISSING.search(source)))


def _unclear(source: str) -> bool:
    if len(source) > 512 or _caveat(source):
        return True
    line = _REF.sub("", source)
    return bool(_INVALID.search(line) or (re.search(r"[0-9]", line) and
                (_CURRENCY.search(line) or _LEFTOVER.search(line))))


def _verify(clean: list, parts: list, kinds: list[str]) -> tuple[list, list]:
    sources = {doc["id"]: doc["text"] for doc in clean}
    facts, found = [], set()
    ambiguous = {d["id"] for d in clean if _caveat(d["title"])}
    for part in parts:
        doc, source, start, end = (part[k] for k in ("doc", "source", "start", "end"))
        if "hit" not in part:
            if _unclear(source):
                ambiguous.add(doc)
            continue
        exact = sources[doc][start:end]
        if source != exact or _parse(exact, kinds, True) != part["hit"]:
            raise ValueError("verification_error")
        if len(facts) == 128:
            raise ValueError("too_many_facts")
        facts.append({"id": f"F{len(facts) + 1}", **part["hit"], "doc": doc,
                      "source": source, "start": start, "end": end})
        found.add(doc)
    unknown = [k for k in sources if k in ambiguous or k not in found]
    return facts, unknown


def _reconcile(scenario: str, facts: list, kinds: list[str]) -> dict:
    conflicts, inputs = [], {}
    for kind in kinds:
        rows = [f["fen"] for f in facts if f["kind"] == kind]
        values = set(rows)
        # Credits lack stable identifiers. Duplicate amounts could represent
        # separate adjustments. Never guess how many to apply.
        if len(values) > 1 or (kind == "credit" and len(rows) > 1):
            conflicts.append(kind)
        elif len(values) == 1:
            inputs[kind] = rows[0]
        if kind == "quote" and len(values) > 1:
            inputs[kind] = min(values)  # v1 motor preview still escalates.
    missing = [k for k in _REQUIRED[scenario] if not any(f["kind"] == k for f in facts)]
    return {"inputs": inputs, "missing": missing, "conflicts": conflicts}


def _calculate(scenario: str, rules: dict, reconciled: dict) -> dict:
    formula = {
        "invoice": "invoice − credit; Δ = invoice − credit − min(po, receipt)",
        "motor": "max(0, min(lowest quote, limit) − deductible)",
        "complaint": "coupon × 1"
    }[scenario]
    inputs = reconciled["inputs"]
    amount = variance = None
    if not reconciled["missing"] and (not reconciled["conflicts"] or scenario == "motor"):
        if scenario == "motor":
            amount = max(0, min(inputs["quote"], rules["limit"] * 100) - rules["deductible"] * 100)
        elif scenario == "complaint":
            amount = rules["coupon"] * 100
        elif inputs["invoice"] >= inputs.get("credit", 0):
            amount = inputs["invoice"] - inputs.get("credit", 0)
            variance = amount - min(inputs["po"], inputs["receipt"])
    return {"formula": formula, "amount": amount, "variance": variance}


def _route(scenario: str, rules: dict, quarantine: list, clean: list, unknown: list,
           reconciled: dict, finance: dict) -> dict:
    reasons = []
    inputs = reconciled["inputs"]
    amount, variance = finance["amount"], finance["variance"]
    if quarantine:
        reasons.append("quarantine")
    if reconciled["conflicts"]:
        reasons.append("conflict")
    if "po" in inputs and "receipt" in inputs and inputs["po"] != inputs["receipt"]:
        reasons.append("mismatch")
    if "invoice" in inputs and inputs.get("credit", 0) > inputs["invoice"]:
        reasons.append("overcredit")
    if variance is not None and abs(variance) > rules["tolerance"] * 100:
        reasons.append("variance")
    if scenario == "complaint" and any(re.search(r"12315|regulator|监管", d["text"], re.IGNORECASE | re.ASCII)
                                       for d in clean):
        reasons.append("regulator")
    escalate = bool(reasons)
    if reconciled["missing"]:
        reasons.append("missing")
    if unknown:
        reasons.append("unknown")
    hold = bool(reconciled["missing"] or unknown)
    review = amount is not None and amount > rules["reviewLimit"] * 100
    if review:
        reasons.append("limit")
    decision = "escalate" if escalate else "hold" if hold else "review" if review else "ready"
    return {"decision": decision, "reasons": reasons or ["matched"]}


def analyze(case: dict) -> dict:
    """Run a bounded investigation. No tool can be supplied by the caller."""
    scenario, documents, rules = _validate(case)
    kinds = _REQUIRED[scenario].copy()
    if scenario == "invoice":
        kinds.append("credit")
    trace = []

    def tool(name, args, run, summarize=lambda x: x):
        result = run()
        trace.append({"tool": name, "input": args, "output": summarize(result)})
        return result

    quarantine, clean = tool("screen", {"documents": len(documents)},
                             lambda: _screen(documents),
                             lambda x: {"quarantine": x[0], "accepted": len(x[1])})
    parts = _clauses(clean)

    def counts(result):
        return {"matched": result[0], "unresolved": len(result[1])}

    _, pending = tool("extract", {"clauses": len(parts), "kinds": kinds},
                      lambda: _extract(parts, kinds, False), counts)
    if pending:
        tool("retry", {"clauses": len(pending), "attempt": 1, "budget": 1},
             lambda: _extract(pending, kinds, True), counts)
    facts, unknown = tool("verify", {"documents": len(clean)}, lambda: _verify(clean, parts, kinds),
                          lambda x: {"confirmedSpans": [f["id"] for f in x[0]], "unknown": x[1]})
    reconciled = tool("reconcile", {"required": _REQUIRED[scenario].copy()},
                      lambda: _reconcile(scenario, facts, kinds),
                      lambda x: {**x, "evidence": {k: [f["id"] for f in facts if f["kind"] == k] for k in kinds}})
    finance = tool("calculate", {"rules": rules, "inputs": reconciled["inputs"]},
                   lambda: _calculate(scenario, rules, reconciled))
    action = tool("route", {"scenario": scenario, "reviewLimit": rules["reviewLimit"], "unit": "CNY"},
                  lambda: _route(scenario, rules, quarantine, clean, unknown, reconciled, finance))
    timeline = [d["id"] for d in sorted(documents, key=lambda d: d["date"])]
    return {"scenario": scenario, "rules": rules, "version": "2.0", "facts": facts, "timeline": timeline,
            "quarantine": quarantine, "unknown": unknown, "trace": trace, **reconciled, **finance, **action}
