# Process Maps — Current State vs Future State
# 流程图：现状与未来态

## Current state (motor claims, generic enterprise)
**Pain points in red.** All stages are manual; the handler is the integrator of evidence.

```mermaid
flowchart TD
    A[Documents arrive<br/>email · PDF · photo · records] --> B[Manual reading & note-taking<br/>🔴 fragmented, error-prone]
    B --> C[Manual cross-checking<br/>🔴 conflicts missed ~ often]
    C --> D[Senior review<br/>🔴 bottleneck: 96 min avg]
    D --> E{Compliance checklist}
    E --> F[Payout calculation by hand<br/>🔴 errors reach payment]
    F --> G[Settlement]
    G --> H[Audit trail: email threads & spreadsheets<br/>🔴 not tamper-evident]
```

Characteristics (simulated 30-day baseline, fictional):
- 366 minutes average handling time across 6 stages
- 12% rework rate (mostly re-extraction and re-checking)
- Investigation stage is the single largest time consumer (96 min/case)
- The handler, not the system, is the "integration point" for evidence

## Future state (with EDIS)
The system becomes the integrator; humans move to judgment and approval.

```mermaid
flowchart TD
    A[Documents arrive<br/>email · PDF · image · records] --> B[EDIS ingestion & extraction<br/>✅ facts with provenance]
    B --> C[Timeline & conflict detection<br/>✅ automated]
    C --> D[Agent pipeline<br/>document · investigator · process · compliance]
    D --> E[Risk score + deterministic calculation<br/>✅ no model arithmetic]
    E --> F{Auto thresholds}
    F -->|low risk & complete| G[Straight-through settlement<br/>✅ seconds, auto-eligible]
    F -->|consequential| H[Human approval gate<br/>✅ named approver, reasons shown]
    H --> G
    D --> I[Evidence map & audit chain<br/>✅ every finding traceable]
    G --> J[Ops dashboard: bottleneck, cost, ROI]
```

What changes:
| Stage | Before | After | Who does it |
|---|---|---|---|
| Intake & collection | 38 min manual | 25 min (35% faster) | System + handler |
| Extraction & timeline | 52 min manual | 16 min (70% faster) | **System** |
| Investigation & consistency | 96 min manual | 58 min (40% faster) | System proposes, handler verifies |
| Compliance screening | 44 min | 31 min (30% faster) | **System** |
| Decision & approval | 71 min | 53 min (25% faster) | Human, with reasons pre-assembled |
| Settlement | 65 min | 59 min | System/human |

*(Reduction factors are simulated assumptions, adjustable in the dashboard.)*

## Complaint-handling scenario (same engine, different rule set)
Current: CRM ↔ payment gateway ↔ carrier records are reconciled by an agent reading screens; refund failures surface only when the customer calls again.
Future: the same ingestion → reconstruction → decision pipeline correlates the gateway log with the CRM promise automatically, flags "refund failed, customer not notified", recommends retry + compensation + carrier recovery, and requires senior sign-off when the customer mentions the regulator.
