> Historical README for 6057ff1. Original claims, timings and screenshots are preserved here for comparison. See [the current guide](../README.md) and [the audit](DECISIONS.md) for corrections.

# Enterprise Decision Intelligence Studio · 企业智能决策工作台

**Evidence-led investigation & decision platform for complex case work — bilingual (EN/中文), offline-capable, vendor-neutral.**

[![CI](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/actions/workflows/ci.yml) [![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](../LICENSE) [![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/) [![Offline demo](https://img.shields.io/badge/demo-offline%20%2B%20zero%20cost-8b5a00)](#-run-it-in-5-minutes)

---

## The 15-second version

> Complex business decisions (insurance claims, customer complaints) fail on **fragmented evidence, unexplained judgment and invisible cost**. This open-source platform runs specialised AI agents over the full case pack, reconstructs the timeline, maps **every finding to its source**, computes money decisions with **deterministic rules — never a language model** — and stops for a **named human approval** on anything consequential. Bilingual. Auditable. Runs on your laptop with **zero API keys and zero cost**.

**30秒版本**：复杂业务决策（保险理赔、客户投诉）败在证据碎片化、判断不可解释、成本不可见。本平台用专业化 AI 智能体分析全部案件材料，重建时间线，**每个发现都能追溯来源**；金额计算交给**确定性规则——绝不交给大模型**；重大决策必须由**具名审批人**确认。中英双语、全程审计，在你的笔记本上**零密钥、零成本**运行。

| | |
|---|---|
| Flagship demo | Motor insurance claim with conflicting quotes, a missing police report, and a live prompt-injection attack |
| Second scenario | Customer complaint / service operations (same engine, different rule set) |
| AI posture | 5 specialised agents; narration-only LLM, pluggable OpenAI-compatible provider (Qwen / DeepSeek / vLLM / Ollama) |
| Offline mode | Deterministic simulated AI, clearly labelled — no keys, no network, no cost |
| Engineering | 38 automated tests · CI · Docker · hash-chained audit · prompt-injection quarantine |

![Dashboard](../screenshots/dashboard-en.png)

---

## 🚀 Run it in 5 minutes

```bash
git clone <your-fork-url> enterprise-decision-intelligence-studio
cd enterprise-decision-intelligence-studio/server
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Open **http://localhost:8000** — no API keys, no external services.

**Docker alternative**: `docker compose up` from the repo root, then open the same URL.

**First click path** (matches the 90-second script in [`docs/demo-script.md`](demo-script.md)):
1. **Cases** → open `CLM-2026-0417` → **Analyze**
2. Documents tab → see the quarantined prompt-injection email
3. **Timeline** → conflicting quotes, evidence gaps
4. **Evidence Map** → every finding traced to sources (verified / inferred / unknown)
5. **Decision & Calculation** → deterministic payout math + human approval gate
6. Switch **EN / 中文** anytime, top right

## What it actually does

| Capability | Implementation |
|---|---|
| Ingest emails, PDFs, images, records, notes | Typed document model with trust levels; seeded bilingual synthetic cases |
| Fact extraction with provenance | Deterministic regex + context classification (`engine/extraction.py`), every fact carries doc id, span, sentence |
| Timeline & conflict detection | Chronology with day grouping, conflict flags, >72h gap detection, density rail |
| Evidence map v2 | Documents → facts → findings graph with pan/zoom, filters, and a detail panel showing the original source excerpt; verified / inferred / unknown status by corroboration rules |
| 5 specialised agents | Document, Investigator, Process, Compliance, Recommender (`agents/agents.py`) — visualised as a live animated pipeline on every analysis run |
| Deterministic decisions | Weighted risk scoring, payout formulas, thresholds — plain Python, fully unit-tested |
| Human approval gates | Consequential decisions require a named approver; auto path only below thresholds |
| Business rules without code | Versioned JSON rule sets, validated, editable in UI, reset-able (`api/rules`) |
| Ops dashboard | Animated KPIs, stage-time charts, donut workload share, savings breakdown, ROI with a sensitivity slider — all assumptions labelled & adjustable |
| Command palette (⌘K) | Fuzzy search across cases and actions; keyboard-first navigation (g d / g c / g r / g a) |
| Dual theme | Light & dark mode, persisted; print-ready executive case summary (one click to PDF) |
| Security | Prompt-injection patterns detected & quarantined; untrusted sources can't produce "verified" facts |
| Audit | Append-only hash-chained JSONL, `GET /api/audit/verify` |
| Bilingual | UI + all findings/reasons/next steps in EN & 中文 |
| Provider portability | OpenAI-compatible HTTP only: DashScope compatible-mode, DeepSeek, Moonshot, vLLM, Ollama — swap with 3 env vars |

## Architecture (summary)

```
SPA (vanilla JS, no build step)
        │ REST, bilingual errors
FastAPI ── Orchestrator ── Agents (5) ── Decision engine (deterministic)
 │              │                          │
 │        Extraction/Timeline/Evidence     │ narration only
 │              │                          ▼
 └── Store ── Audit chain          Provider interface
 (editable rules)                 Simulated (offline) | OpenAI-compatible (live)
```

Trade-offs explained in [`docs/architecture.md`](architecture.md) — including *why the LLM never computes money*.

## Documentation (bilingual where it matters)

| Document | Contents |
|---|---|
| [`docs/business-case.md`](business-case.md) | Executive one-pager (EN + 中文) |
| [`docs/prd.md`](prd.md) | PRD + prioritized roadmap |
| [`docs/process-maps.md`](process-maps.md) | Current-state vs future-state process maps |
| [`docs/architecture.md`](architecture.md) | Solution architecture & design trade-offs |
| [`docs/roi-model.md`](roi-model.md) | Transparent ROI model, formulas, sensitivity |
| [`docs/deployment-china.md`](deployment-china.md) | China deployment & adoption strategy (PIPL-aware) |
| [`docs/evaluation-framework.md`](evaluation-framework.md) | Accuracy, traceability, latency, cost, human-review metrics |
| [`docs/demo-script.md`](demo-script.md) | 90-second executive demo script (EN + 中文) |
| [`docs/portfolio-copy.md`](portfolio-copy.md) | LinkedIn & BOSS直聘 copy, both languages |
| [`docs/decision-log.md`](decision-log.md) | Why this concept (benchmarked vs 4 alternatives on live Shanghai JDs) |

## Configuration

Copy `.env.example` → `.env` (all optional — offline is the default):

```bash
EDIS_MODE=offline                     # or "live"
EDIS_PROVIDER_BASE_URL=               # any OpenAI-compatible /v1 endpoint
EDIS_PROVIDER_API_KEY=
EDIS_PROVIDER_MODEL=                  # e.g. qwen-plus, deepseek-chat, local model name
```

In live mode, agent narration comes from the configured endpoint (content is injection-sanitised first); findings, scores and payouts remain deterministic. If the endpoint fails, the app degrades to the simulated provider instead of breaking the demo.

## Tests, CI, quality

```bash
cd server && python -m pytest tests -v     # 38 tests
```

Covers: extraction & provenance, verified/inferred status logic, conflict detection, prompt-injection quarantine & sanitisation (EN + 中文 payloads), audit tamper detection, decision maths (deductible, caps, thresholds), rule-change → outcome-change, bilingual 404/422 error shapes, dashboard math, determinism (two runs byte-identical).

CI (`.github/workflows/ci.yml`): Python 3.11, full test suite, plus a boot smoke test that analyzes the flagship case via HTTP.

### Measured verification (this repository, not claimed benchmarks)

| Check | Result |
|---|---|
| Test suite | **38 passed**, 0 failed (pytest, Python 3.13) |
| Offline boot to serving | ~3 s (uvicorn, cold start) |
| Full analysis of 8-document flagship case | 18 findings; **16 ms** warm HTTP request (measured), ~0.3 s cold including interpreter start; deterministic |
| Re-analysis byte-identical (minus timestamp) | verified by `test_api.py::test_analysis_second_run_is_identical` |
| Prompt injection attempts in flagship email | 3 vectors detected (instruction override, system impersonation, auto-approve demand) — all quarantined |
| UI verification v2 (Playwright DOM audit, 1440px + 390px, EN + ZH, light + dark) | **30 checks passed**: KPI count-ups, donut/breakdown charts, dark-mode token swap, ⌘K palette search + navigation, live pipeline animation (6 stages, auto-closes), evidence-map node click → source-excerpt detail panel, filters, fit-view, timeline day grouping + conflict filter, print button, empty-approver rejection, ZH rendering, mobile menu; **0 JS console errors** |
| External network calls made by the app in offline mode | **0** (no CDN assets, no webfonts, no telemetry) |
| Marginal cost per analysis (offline) | **¥0** |

## Screenshots

| | |
|---|---|
| ![Dashboard](../screenshots/dashboard-en.png) | ![Command palette](../screenshots/command-palette-en.png) |
| ![Analysis pipeline](../screenshots/analysis-pipeline.png) | ![Evidence map](../screenshots/evidence-map-en.png) |
| ![Timeline](../screenshots/timeline-en.png) | ![Decision](../screenshots/decision-en.png) |
| ![Dark mode](../screenshots/case-dark-mode.png) | ![Dashboard ZH](../screenshots/dashboard-zh.png) |
| ![Decision ZH](../screenshots/decision-zh.png) | ![Rules ZH](../screenshots/rules-zh.png) |

## Repository layout

```
├── server/app/            # FastAPI backend
│   ├── agents/            #   5 agents + orchestrator
│   ├── engine/            #   extraction, evidence, decision, dashboard
│   ├── providers/         #   simulated (offline) + OpenAI-compatible
│   ├── security/          #   injection defense, hash-chained audit
│   ├── core/              #   config, typed domain models
│   ├── data/              #   seeded fictional cases, rules, ops baseline
│   └── main.py            #   REST API + static hosting
├── server/tests/          # 38 pytest tests
├── web/                   # bilingual SPA (no build step)
├── docs/                  # business & engineering documentation
├── screenshots/           # captured from the running app
├── .github/workflows/     # CI
├── Dockerfile / docker-compose.yml
└── .env.example
```

## Important disclaimers

- **All data is fictional.** Cases, people, companies, amounts and operational baselines were invented for demonstration. No customer data, employer IP or confidential documents are used.
- **Simulated outputs are labelled.** In offline mode (default), "AI narration" is deterministically generated from the actual analysis and badged `simulated` throughout the UI. The analysis, scoring and calculations are real code — that's the point.
- **Not production advice.** Insurance/compliance outcomes shown are simplified demonstrations of method, not underwriting guidance.

## License

Apache-2.0 — see [LICENSE](../LICENSE). Dependencies (FastAPI, uvicorn, pydantic, httpx, pytest) are permissively licensed.
