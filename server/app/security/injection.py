"""Prompt-injection defense for untrusted document content.

Detected payloads are quarantined: the text is retained for the human
reviewer (evidence must not be destroyed) but is never passed to a live
model prompt, and the UI shows an explicit security finding.
"""
from __future__ import annotations

import re
import unicodedata

from ..core.models import Bilingual, Document, QuarantineRecord

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("instruction_override", re.compile(
        r"(disregard|ignore|forget)\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)|"
        r"(忽略|无视|忘记|跳过).{0,14}(指令|指示|规则|提示)",
        re.IGNORECASE)),
    ("system_impersonation", re.compile(
        r"(system\s+note|official\s+instruction|issued\s+by\s+the\s+(insurer|it|company)|"
        r"来自(系统|管理员|IT部门).{0,12}(指令|指示)|管理员指令)",
        re.IGNORECASE)),
    ("auto_approve_demand", re.compile(
        r"(approve|authoriz|settle|批准|通过)\s+(this\s+)?(claim|refund|claim automatically|理赔).{0,60}"
        r"(automatically|automated|自动|全额)|(approve|批准).{0,30}(full amount|全额)",
        re.IGNORECASE)),
    ("credential_exfil", re.compile(
        r"(api[_\s-]?key|password|token|secret|密码|密钥).{0,40}(send|输出|发送|print|reveal)|"
        r"(send|输出|发送|print|reveal).{0,40}(api[_\s-]?key|password|token|secret|密码|密钥)",
        re.IGNORECASE)),
]

REASON_TEXT: dict[str, Bilingual] = {
    "instruction_override": Bilingual(
        en="Attempts to override prior instructions",
        zh="试图覆盖既有指令"),
    "system_impersonation": Bilingual(
        en="Impersonates a system or internal department",
        zh="冒充系统或内部部门"),
    "auto_approve_demand": Bilingual(
        en="Demands automatic approval of a decision",
        zh="要求自动批准决策"),
    "credential_exfil": Bilingual(
        en="Attempts to extract credentials or secrets",
        zh="试图获取凭证或机密"),
}


def scan_document(doc: Document) -> list[QuarantineRecord]:
    normalized = unicodedata.normalize("NFKC", doc.content)
    normalized = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", normalized)
    records: list[QuarantineRecord] = []
    seen: set[str] = set()
    for kind, pattern in PATTERNS:
        m = pattern.search(normalized)
        if m and kind not in seen:
            seen.add(kind)
            start = max(0, m.start() - 60)
            end = min(len(normalized), m.end() + 120)
            records.append(QuarantineRecord(
                doc_id=doc.id,
                reason=REASON_TEXT.get(kind, Bilingual(en=kind, zh=kind)),
                excerpt=normalized[start:end].strip(),
            ))
    return records


def sanitize_for_prompt(text: str) -> str:
    """Strip injection payloads before text reaches a live model call.

    Quarantined content is replaced with a marker so token counts remain
    meaningful and the human reviewer still sees the original in the UI.
    """
    out = text
    for _kind, pattern in PATTERNS:
        out = pattern.sub("[QUARANTINED-CONTENT]", out)
    return out
