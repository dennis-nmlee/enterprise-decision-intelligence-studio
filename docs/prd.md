# Product Requirements Document & Roadmap
# 产品需求文档与路线图

**Product**: Enterprise Decision Intelligence Studio (EDIS) · **Version**: 1.0 (portfolio reference implementation)

## 1. Vision
Give operations and claims teams an evidence-led workspace where every complex-case decision is fast, explainable, auditable and bounded by human approval — in both English and Chinese.

## 2. Users & personas
| Persona | Needs | EDIS answer |
|---|---|---|
| Case handler / adjuster (处理人/核损员) | See the whole case at once; not miss conflicts | Timeline, evidence map, open questions |
| Team lead / senior handler (主管) | Know which cases need humans, and why | Risk score, decision reasons, approval gates |
| Business owner / product owner (业务负责人) | Change rules without engineering | Rules configuration UI, no redeploy |
| Compliance / audit (合规审计) | Tamper-evident trail of who decided what | Hash-chained audit log |
| Executive (管理层) | Cost, bottleneck, ROI visibility | Operations dashboard with labelled assumptions |

## 3. Functional requirements (v1.0 — implemented)
| # | Requirement | Status |
|---|---|---|
| F1 | Ingest synthetic emails, PDFs (text extraction), images (OCR text), structured records, notes | Done |
| F2 | Fact extraction with provenance (doc id + span + sentence) | Done |
| F3 | Timeline reconstruction, chronological, conflict flags | Done |
| F4 | Evidence map linking findings to sources; verified / inferred / unknown status | Done |
| F5 | Five specialised agents with deterministic findings + optional LLM narration | Done |
| F6 | Deterministic rules engine + calculations (risk score, payout) | Done |
| F7 | Human approval gate for consequential decisions; named approver required | Done |
| F8 | Ops dashboard: stage times, bottleneck, workload, cost/case, savings, ROI — adjustable, labelled | Done |
| F9 | Rules configuration UI (thresholds, weights, workflow) with validation + reset | Done |
| F10 | Bilingual EN/zh across UI and analysis content | Done |
| F11 | Offline deterministic demo mode (no keys, no network) | Done |
| F12 | Pluggable OpenAI-compatible provider (DashScope / DeepSeek / vLLM / Ollama) | Done |
| F13 | Prompt-injection detection & quarantine | Done |
| F14 | Audit trail, hash-chained, with verification endpoint | Done |
| F15 | Automated tests (38) + CI + Docker | Done |

## 4. Non-functional requirements
- **Performance**: full 5-agent analysis of an 8-document case completes in < 1s offline (measured ~0.3s; see README verification table).
- **Portability**: Python 3.11+, no database server, no CDN assets, no build step.
- **Privacy**: offline mode has zero data egress; live mode sends only sanitised text to the configured endpoint.
- **Cost**: zero marginal cost in offline mode; live mode cost is a function of the chosen provider (self-hostable).
- **Licensing**: Apache-2.0; dependencies MIT/BSD-class.

## 5. Out of scope for v1 (deliberate)
- Real document ingestion pipelines (email servers, scanners) — interface designed, stubbed with synthetic files.
- Real OCR/vision models — image documents carry simulated OCR text, clearly labelled.
- User accounts/SSO — single-tenant demo with audit actor names.
- LLM-driven fact extraction (live mode) — architecture supports it; deterministic extraction ships first so outputs stay testable.

## 6. Prioritized roadmap
| Phase | Scope | Rationale |
|---|---|---|
| **P0 (shipped)** | Offline decision pipeline, evidence map, rules config, dashboard, audit, security | Prove the decision architecture end-to-end |
| **P1** | Real ingestion connectors (email/IMAP, shared drive); document store; RBAC + SSO | Move from demo data to production data |
| **P2** | Live-mode LLM extraction with schema validation + human spot-check queue; RAG over policy library | Deepen automation where evidence permits |
| **P3** | Multi-scenario authoring (new rule sets via UI); batch mode over case backlogs; workload routing | Scale across P&L lines |
| **P4** | Model evaluation harness in CI (accuracy, traceability, latency, cost — see evaluation framework); A/B rules versioning | Continuous quality governance |

## 7. Key product principles
1. **Evidence before conclusions** — every finding cites documents.
2. **Deterministic money** — a language model never computes a payout.
3. **Humans decide consequences** — the system recommends, a named person approves.
4. **Label the simulation** — no synthetic number pretends to be real.
5. **Bilingual by default** — EN/中文 is not an afterthought.
