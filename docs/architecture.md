# Solution Architecture & Design Trade-offs
# 解决方案架构与设计取舍

## System architecture

```mermaid
flowchart LR
    subgraph Client
        UI[Bilingual SPA<br/>web/ · vanilla JS · no build step]
    end
    subgraph Server[FastAPI · server/app]
        API[REST API<br/>cases · analysis · rules · ops · audit]
        ORCH[Orchestrator]
        AG1[Document Agent]
        AG2[Investigator Agent]
        AG3[Process Agent]
        AG4[Compliance Agent]
        DEC[Decision Engine<br/>deterministic scoring & payout]
        ENG[Extraction / Timeline / Evidence]
        SEC[Injection defense · Audit chain]
        STORE[(Runtime store<br/>cases · editable rules · JSONL audit)]
    end
    subgraph Providers[Provider abstraction]
        SIM[Simulated provider<br/>offline · deterministic]
        LIVE[OpenAI-compatible provider<br/>DashScope / DeepSeek / vLLM / Ollama]
    end
    UI -->|fetch /api| API --> ORCH
    ORCH --> ENG --> SEC
    ORCH --> AG1 & AG2 & AG3 & AG4
    ORCH --> DEC
    AG1 & AG2 & AG3 & AG4 -->|narration only| Providers
    ORCH --> STORE
    API --> STORE
```

## Module boundaries (interfaces)
| Boundary | Interface | Why it is stable |
|---|---|---|
| Frontend ↔ backend | REST JSON, bilingual error shape `{error:{en,zh}}` | UI can be replaced wholesale |
| Engine ↔ agents | Typed models (`Case`, `Fact`, `Finding`, `Decision`) in `core/models.py` | Agents can be added without touching the decision engine |
| App ↔ model providers | `LLMProvider` protocol (`narrate`, `complete`) | Swap vendors with 3 env vars; offline default |
| Rules ↔ code | Versioned JSON rule sets (runtime-editable) | Business owners change behavior without deploys |
| Analysis ↔ persistence | Store class (cases, rules, audit) | Swap JSON/SQLite/enterprise DB later |

## Key design decisions & trade-offs
1. **Deterministic reasoning core, LLM at the edges.** Findings, scores and payout math are plain Python; the LLM (when live) only narrates. *Trade-off*: less "AI magic" in the reasoning — chosen deliberately because monetary conclusions must be reproducible and testable; a model hallucinating a payout is a business incident, not a demo glitch.
2. **Offline simulated provider as first-class mode.** The demo runs with zero keys, zero network, zero cost. *Trade-off*: narration is templated — accepted because honesty ("simulated" badges everywhere) beats a fragile paid-key demo on a recruiter's laptop.
3. **Regex/keyword extraction instead of LLM extraction (v1).** Deterministic, unit-testable, fast. *Trade-off*: limited to seeded document formats; roadmap P2 adds schema-validated LLM extraction behind the same `Fact` interface.
4. **No frontend framework / no build step.** Vanilla JS SPA in three files. *Trade-off*: less component machinery — chosen for zero-friction review and running by non-engineers.
5. **Runtime rule copies, not code constants.** Rules ship as packaged JSON, are copied to a writable runtime dir, edited via API, reset-able. *Trade-off*: rule files are data, so they need validation — implemented in `store.validate_rules` with bilingual errors.
6. **JSONL hash-chained audit instead of a database.** Append-only file, verifiable via `GET /api/audit/verify`, easy to forward to a SIEM. *Trade-off*: no concurrent writers at scale — fine for the reference implementation, swap for DB-backed audit in P1.
7. **Injection defense before any model call.** All document content is pattern-scanned; quarantined text is shown to humans but never sent to providers (`sanitize_for_prompt`). *Trade-off*: pattern list is not exhaustive — defence-in-depth requires the same content to also be excluded from live prompts, which it is.
8. **Provider-agnostic China strategy.** The only model interface is OpenAI-compatible HTTP, which DashScope compatible-mode, DeepSeek, Moonshot, vLLM and Ollama all speak. No vendor SDK anywhere in the codebase.

## Security & privacy model
- Untrusted external documents are flagged at ingest (`trust: untrusted`); facts from them can never reach "verified" without corroboration.
- Prompt-injection payloads are quarantined and surfaced as high-severity security findings.
- Offline mode: no data leaves the process. Live mode: only sanitised analysis JSON is sent to the configured endpoint.
- Approval of consequential decisions requires a named human; every action appends to the hash chain.
