# Evaluation Framework
# 评估框架

How to measure whether EDIS (or any decision-intelligence system) is actually good — five dimensions with concrete, measurable definitions. The offline demo ships with the harness-friendly interfaces for all five; measured values below are from this repository's own verification runs, not production claims.

## 1. Accuracy / decision concordance
**Definition**: fraction of cases where the system's recommended action agrees with a panel of senior human reviewers on the same evidence pack.
**Protocol**: run N historical closed cases in shadow mode; two senior reviewers decide independently; measure agreement, disagreement reasons, and harm direction (false approval vs false block).
**Current portfolio evidence**: the flagship case reproduces the "investigate + reconcile quotes + require police report" outcome a senior adjuster would demand; the simple case routes to the auto path. Concordance on a real backlog is a pilot metric, not claimed here.

## 2. Evidence traceability
**Definition**: % of findings and every monetary figure that link to at least one source document (with span).
**Measured here**: 100% by construction — the decision layer can only reference facts extracted with provenance; there is no code path that emits an uncited number. Tests assert provenance on every fact (`test_engine.py::test_every_fact_has_provenance`).

## 3. Latency
**Definition**: end-to-end time from "analyze" click to full analysis payload (5 agents + decision + evidence graph).
**Measured here**: 16 ms (warm HTTP request, 8-document case, offline mode) and ~0.3 s cold including interpreter start (deterministic engine, local process). Live mode adds provider round-trips; the design keeps the model at the narration edge so latency scales with one call per analysis.

## 4. Cost
**Definition**: marginal cost per analyzed case.
**Measured here**: ¥0 in offline mode (no external calls). In live mode: one narration request per analysis over a small JSON payload — with a self-hosted model, marginal compute only. Token spend is bounded by design because documents are not sent wholesale; only the compact analysis summary is.

## 5. Human review rate
**Definition**: % of cases routed to a human gate vs auto-eligible.
**Measured here**: 1 of 3 demo cases (33%) is auto-eligible; the flagship routes to investigation, the complaint to senior handler. The rate is a *business dial* (thresholds in the rules UI), not a fixed property: the framework measures where the dial sits and whether reviewers agree with the gate placements.

## Scoring template (pilot scorecard)
| Dimension | Metric | Target (pilot) | Measured | Status |
|---|---|---|---|---|
| Concordance | agreement with senior panel | ≥ 85% | shadow-mode KPI | to measure |
| Traceability | findings with source links | 100% | 100% (constructed + tested) | ✅ |
| Latency | p95 analysis time | < 5 s | ~0.3 s offline | ✅ |
| Cost | marginal cost/case | ¥0–¥0.5 | ¥0 offline | ✅ |
| Human review | gate rate in agreed band | 20–60% | 66% (demo set) | configurable |

## Failure-mode drills (included in the demo)
- Conflicting evidence → conflict finding + timeline flag (quote 42,800 vs 31,500).
- Missing evidence → required-document finding + open question (police report).
- Prompt injection → quarantined, never sent to a model, surfaced to the reviewer.
- Ambiguity → unknown/open-question state rather than a fabricated fact.
- Invalid business input → bilingual validation error, no partial save (rules API).
