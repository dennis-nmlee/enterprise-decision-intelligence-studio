# Deployment & Adoption Strategy for Enterprises in China
# 面向中国企业的部署与落地策略

## 1. Deployment topologies (all vendor-neutral)

| Topology | Model serving | Where EDIS runs | Fit |
|---|---|---|---|
| **A. Fully private** | Self-hosted open-source models (Qwen via vLLM / Ollama on GPU node) | Customer VM / Kubernetes in their VPC | Regulated insurers; data never leaves premises |
| **B. Domestic cloud** | DashScope compatible-mode / Bailian, DeepSeek API, or cloud-hosted vLLM | Alibaba Cloud / Tencent Cloud / Huawei Cloud container service | Fast start, mainland-region endpoints only |
| **C. Hybrid pilot** | Offline deterministic mode only (no model) during evaluation; enable a domestic provider after sign-off | Single VM | Lowest-risk 4-week proof of value |

No vendor SDK exists in the codebase: the only model interface is OpenAI-compatible HTTP, so switching providers or moving from an API to a self-hosted cluster is a configuration change (`EDIS_PROVIDER_BASE_URL/MODEL/API_KEY`), not a refactor.

## 2. Data protection & compliance posture
- Personal information stays inside the case boundary: offline mode has zero egress; live mode sends only sanitised analysis JSON to the configured endpoint.
- To align with PIPL (个人信息保护法) practice in regulated deployments: pseudonymise PII before ingestion (interface prepared), keep the audit chain append-only, and restrict live prompts to the minimum analysis payload.
- The hash-chained audit log supports internal audit and regulator questions ("who approved what, on which evidence").
- Human approval is structural, not optional: consequential amounts route to a named approver by rule.

## 3. Adoption playbook (4-week proof of value)
1. **Week 0 — scope**: pick one complex scenario (e.g. motor claims above ¥20k) and 3 handlers. Define success metrics up front (see evaluation framework): decision concordance with senior reviewers, evidence traceability rate, stage-time reduction, human review rate.
2. **Week 1 — data**: connect the document sources (or start with the file-drop intake), load 30 historical closed cases as shadow mode.
3. **Weeks 2-3 — shadow run**: EDIS runs alongside humans; no auto-execution. Handlers see the evidence map and recommendations; concordance and misses are logged weekly. Rules are tuned by the business owner in the UI (thresholds, indicator weights) — no engineering tickets.
4. **Week 4 — decision**: review measured concordance/latency/cost; if thresholds met, enable the straight-through path for the low-risk band only, keep the human gate for everything above it.

## 4. Operating model
- Rules ownership: business owner (product/ops lead) — configurable without code, every change audited.
- Model ownership: platform team; provider swap is a config change.
- Quality governance: monthly evaluation report from the same metrics used in the pilot; rules version history and audit chain as the evidence base.

## 5. Cost structure (directional, for planning)
- Software licence: open-source (Apache-2.0) — no per-seat licence.
- Run cost driver: model serving. Self-hosted Qwen-class models on one modest GPU node or CPU for smaller models; zero external API spend in topology A.
- People cost: no new headcount for the pilot; rules maintained by existing business owners.
