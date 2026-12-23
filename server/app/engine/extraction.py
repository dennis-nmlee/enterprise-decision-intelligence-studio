"""Deterministic fact and event extraction from document text.

This is a real (if lightweight) extraction pipeline: regex patterns over
document text, with sentence-level context classification into canonical
fact labels. It runs offline, is fully deterministic and unit-tested.
In live mode the same interface can be fed by an LLM extraction step;
the downstream engine only ever consumes Fact objects with provenance.
"""
from __future__ import annotations

import re
from datetime import datetime

from ..core.models import Bilingual, Case, Document, Fact, TimelineEvent

AMOUNT_RE = re.compile(
    r"(?:(?:CNY|cny|RMB|¥|人民币)\s?((?=[\d,]*\d)[\d,]+(?:\.\d+)?)|((?=[\d,]*\d)[\d,]+(?:\.\d+)?)\s?(?:CNY|元))")
DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
TIME_RE = re.compile(r"\b(\d{1,2}):(\d{2})\b")
PLATE_RE = re.compile(r"\b(?:Hu-[A-Z]-[0-9A-Z]{4,5}|沪[A-Z]·?[0-9A-Z]{4,5})\b")
SENTENCE_SPLIT = re.compile(r"(?<=[.;；。|])\s+")

# Canonical labels -> context keywords (English and Chinese).
LABEL_KEYWORDS: dict[str, list[str]] = {
    "deductible": ["deductible", "免赔"],
    "coverage_limit": ["coverage limit", "limit cny", "保额", "赔偿限额"],
    "prior_claim": ["prior claims", "prior claim", "历史理赔", "上年"],
    "claim_amount": ["estimated repair cost", "claim amount", "索赔金额", "理赔金额", "全额退款", "refund of"],
    "repair_cost": ["total", "quote", "报价", "合计"],
    "loss_date": ["date of loss", "事故日期", "出险日期"],
    "loss_time": ["time of loss", "出险时间"],
    "order_amount": ["order amount", "订单金额"],
    "refund_amount": ["refund", "退款", "全额退款"],
}

LABEL_TEXT: dict[str, Bilingual] = {
    "deductible": Bilingual(en="Policy deductible", zh="保单免赔额"),
    "coverage_limit": Bilingual(en="Coverage limit", zh="保额上限"),
    "prior_claim": Bilingual(en="Prior claim amount", zh="历史理赔金额"),
    "claim_amount": Bilingual(en="Claimed amount", zh="索赔金额"),
    "repair_cost": Bilingual(en="Repair quote total", zh="维修报价合计"),
    "loss_date": Bilingual(en="Date of loss", zh="出险日期"),
    "loss_time": Bilingual(en="Time of loss", zh="出险时间"),
    "order_amount": Bilingual(en="Order amount", zh="订单金额"),
    "refund_amount": Bilingual(en="Refund amount", zh="退款金额"),
}


def _sentences(text: str) -> list[str]:
    parts = [p.strip() for p in SENTENCE_SPLIT.split(text) if p.strip()]
    return parts or ([text] if text else [])


def _classify(sentence: str) -> str | None:
    low = sentence.lower()
    for label, keywords in LABEL_KEYWORDS.items():
        for kw in keywords:
            if kw in low:
                return label
    return None


def _num(raw: str) -> float:
    return float(raw.replace(",", ""))


def extract_facts(doc: Document) -> list[Fact]:
    facts: list[Fact] = []
    trust_conf = {"high": 0.95, "medium": 0.75, "untrusted": 0.35}[doc.trust]
    for sentence in _sentences(doc.content):
        for m in AMOUNT_RE.finditer(sentence):
            raw = m.group(1) or m.group(2)
            label = _classify(sentence) or "amount"
            start = doc.content.find(sentence)
            span = (max(0, start), start + len(sentence))
            facts.append(Fact(
                id=f"{doc.id}-f{len(facts) + 1}",
                label=label,
                label_text=LABEL_TEXT.get(label, Bilingual(en="Monetary amount", zh="货币金额")),
                value=f"{_num(raw):,.0f}",
                doc_id=doc.id,
                span=span,
                sentence=sentence[:240],
                status="inferred",
                confidence=round(trust_conf * (0.9 if label in LABEL_TEXT else 0.7), 2),
            ))
    # Dates and times -> events (timeline), plus labelled loss date facts.
    for sentence in _sentences(doc.content):
        dm = DATE_RE.search(sentence)
        tm = TIME_RE.search(sentence)
        if dm:
            date_val = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
            if "date of loss" in sentence.lower() or "出险日期" in sentence:
                start = doc.content.find(sentence)
                facts.append(Fact(
                    id=f"{doc.id}-f{len(facts) + 1}", label="loss_date",
                    label_text=LABEL_TEXT["loss_date"], value=date_val, doc_id=doc.id,
                    span=(max(0, start), start + len(sentence)), sentence=sentence[:240],
                    status="inferred", confidence=round(trust_conf * 0.9, 2)))
        if tm and ("time of loss" in sentence.lower() or "出险时间" in sentence):
            start = doc.content.find(sentence)
            facts.append(Fact(
                id=f"{doc.id}-f{len(facts) + 1}", label="loss_time",
                label_text=LABEL_TEXT["loss_time"], value=f"{tm.group(1)}:{tm.group(2)}",
                doc_id=doc.id, span=(max(0, start), start + len(sentence)),
                sentence=sentence[:240], status="inferred",
                confidence=round(trust_conf * 0.9, 2)))
    return facts


def extract_events(doc: Document) -> list[TimelineEvent]:
    """Every dated statement in a document becomes a timeline event."""
    events: list[TimelineEvent] = []
    for sentence in _sentences(doc.content):
        dm = DATE_RE.search(sentence)
        tm = TIME_RE.search(sentence)
        if not dm:
            continue
        date_val = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
        time_val = f"T{int(tm.group(1)):02d}{tm.group(2)}" if tm else ""
        # Fallback: use document receive time-of-day for ordering.
        if not tm:
            try:
                time_val = "T" + doc.received_at[11:16].replace(":", "")
            except (ValueError, IndexError):
                time_val = ""
        events.append(TimelineEvent(
            id=f"ev-{doc.id}-{len(events)}",
            ts=f"{date_val}{time_val}",
            sort_key=f"{date_val}{time_val}",
            description=Bilingual(en=sentence[:220], zh=sentence[:220]),
            doc_id=doc.id,
            kind="document" if doc.kind in ("record", "note") else "event",
        ))
    return events


def extract_case(case: Case) -> tuple[list[Fact], list[TimelineEvent]]:
    facts: list[Fact] = []
    events: list[TimelineEvent] = []
    for doc in case.documents:
        facts.extend(extract_facts(doc))
        events.extend(extract_events(doc))
    # Case-level event: opened.
    opened = case.opened_at[:10]
    events.append(TimelineEvent(
        id="ev-case-opened", ts=case.opened_at, sort_key=case.opened_at,
        description=Bilingual(en=f"Case {case.id} opened", zh=f"案件 {case.id} 立案"),
        doc_id="system", kind="case_step"))
    events.sort(key=lambda e: e.sort_key)
    return facts, events


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")
