"""Domain models shared across engine, agents and API.

Every analytical object carries provenance (source document ids and text
spans) so the UI can always answer: "how do you know that?".
"""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Lang = Literal["en", "zh"]
TrustLevel = Literal["high", "medium", "untrusted"]
FactStatus = Literal["verified", "inferred", "unknown"]
Severity = Literal["info", "low", "medium", "high"]


class Bilingual(BaseModel):
    en: str = ""
    zh: str = ""


class Document(BaseModel):
    id: str
    kind: Literal["email", "pdf", "image", "record", "note"]
    filename: str
    title: Bilingual
    received_at: str
    trust: TrustLevel = "medium"
    lang: Lang = "en"
    content: str = ""
    notes: Bilingual = Field(default_factory=Bilingual)


class Case(BaseModel):
    id: str
    scenario: str                     # e.g. motor_insurance, service_complaints
    status: Literal["new", "analyzed", "approved", "closed"] = "new"
    opened_at: str
    summary: Bilingual
    documents: list[Document] = Field(default_factory=list)


class Fact(BaseModel):
    id: str
    label: str                        # canonical machine label, e.g. repair_cost
    label_text: Bilingual
    value: str
    doc_id: str
    span: tuple[int, int] = (0, 0)
    sentence: str                      # human-readable source excerpt
    status: FactStatus = "inferred"
    confidence: float = 0.0


class TimelineEvent(BaseModel):
    id: str
    ts: str                            # ISO-ish timestamp or date
    sort_key: str
    description: Bilingual
    doc_id: str
    kind: Literal["event", "document", "case_step"] = "event"
    conflict: bool = False


class Finding(BaseModel):
    id: str
    agent: str
    severity: Severity = "info"
    title: Bilingual
    detail: Bilingual
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: float = 0.5
    tags: list[str] = Field(default_factory=list)


class QuarantineRecord(BaseModel):
    doc_id: str
    reason: Bilingual
    excerpt: str


class RuleFired(BaseModel):
    rule_id: str
    description: Bilingual
    outcome: str                       # machine outcome, e.g. human_review


class Calculation(BaseModel):
    label: Bilingual
    formula: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    result: str


class Decision(BaseModel):
    action: Literal[
        "approve_payout", "approve_compensation", "investigate",
        "request_documents", "escalate", "reject", "monitor",
    ]
    action_text: Bilingual
    payout: Optional[float] = None
    currency: str = "CNY"
    fraud_score: float = 0.0
    requires_human_approval: bool = True
    reasons: list[Bilingual] = Field(default_factory=list)
    rules_fired: list[RuleFired] = Field(default_factory=list)
    calculations: list[Calculation] = Field(default_factory=list)
    next_steps: list[Bilingual] = Field(default_factory=list)


class AgentRun(BaseModel):
    agent: str
    name: Bilingual
    role: Bilingual
    status: Literal["ok", "skipped", "error"] = "ok"
    findings: list[Finding] = Field(default_factory=list)
    narrative: Bilingual = Field(default_factory=Bilingual)
    simulated: bool = True


class Analysis(BaseModel):
    case_id: str
    generated_at: str
    facts: list[Fact] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    quarantine: list[QuarantineRecord] = Field(default_factory=list)
    open_questions: list[Bilingual] = Field(default_factory=list)
    missing_documents: list[Bilingual] = Field(default_factory=list)
    agent_runs: list[AgentRun] = Field(default_factory=list)
    decision: Optional[Decision] = None
    provider_mode: Literal["offline_simulated", "live"] = "offline_simulated"
    provider_fallback: bool = False
    rule_version: int = 0
