# ADR 02 · Give the reviewer a decision to change

**24 December 2026 · Accepted for the portfolio branch** · Base `6057ff179f56e8568a41a67b6b633536ed880575`. The Apache-2.0 licence and original application remain in place. See [cost and Shanghai role evidence](RESEARCH.md) and [the original replay](legacy-check/baseline-api.txt).

A buyer ordered ¥45,000 of components. Receiving accepted the same amount. The supplier billed ¥46,800. Can finance clear the exception? Start with those three records. Let a visitor distinguish a policy waiver from a real credit. This tests business judgment in under three minutes. A second visit can probe a corrupted document or dispute the economics.

## Ranked findings at the baseline

Ordered by potential to lead to a wrong decision or a lost review. T = trust, E = engineering, U = usability, B = business. Observations cover the repository tree, API replay and UI. They are not defect counts from a production incident.

|Rank|Impact|Observation and consequence|Acceptance or boundary|
|---:|---|---|---|
|1|U,T|README starts with a placeholder clone path. No anonymous runnable page.|Open the link, see a decision immediately.|
|2|T,B|Quarantine is recorded before extract_case runs on the original case. Two facts from a flagged mail survived.|Exclude whole flagged records before extracting.|
|3|B,E|Store.update_rules leaves a previous analysis eligible for approval.|Invalidate review, require reanalysis.|
|4|T,E|A narration timeout returns 500 and hides the calculation.|Simulate timeout, keep deterministic results.|
|5|T,U|Documents endpoint is read-only. A reviewer cannot test new evidence.|Create, edit, import, remove and recalculate.|
|6|T|PDF and photo examples are supplied text, including simulated OCR.|List real parsers. Reject PDF and image input explicitly.|
|7|T|Five agents advertised. Four runs plus a decision function, with fixed order.|Show real dispatch, retry and verification, state who selects tools.|
|8|B|Motor fallback turns absent amounts into zero.|Display an unknown with a hold.|
|9|B|Conflicting quotes can still yield a precise single amount.|Identify contested basis, block sign-off.|
|10|E,B|Original amount extraction formats to whole CNY before calculating.|Integer fen, reject excess decimal places in v2.|
|11|T|Anyone can type a name. No identity verification.|Simulated reviewer, no payment capability.|
|12|B|Only an approve operation. No explicit refusal.|Reject, record reason and revision.|
|13|E|Raw exceptions reach HTTP and audit. Malformed model text is echoed.|Fixed messages, no raw output on failure.|
|14|T|Agent view hardcodes simulated. Live configuration can misstate actual execution.|Report narration source after execution.|
|15|T|Repeated sentences resolve to the first offset via str.find.|Verify exact source offsets in v2.|
|16|B|Next steps include fixed IDs and requests even on unrelated files.|Derive actions from current state.|
|17|B|First example and commercial framing anchor every visit on insurance.|Start with procurement, retain legacy scenarios.|
|18|B|Legacy ROI treats available time as savings and adds a rework estimate.|Discount capacity, include costs, expose loss case.|
|19|U|Dashboard-first flow requires navigating several views before a first calculation.|Pre-run a fictional case. Inline tour.|
|20|U|Refresh depends on a running server, even for the offline demonstration.|Cache public assets after first visit where available.|
|21|E|Analysis RAM, audit files and mutable rules are shared per server.|Public session state isolated by tab, legacy local only.|
|22|E|Unbounded version ranges and CI focused on Python.|Capture exact tested versions, add browser and parity gates.|
|23|E|README lists browser checks without a runnable browser suite.|Check in journeys, measurements and real captures.|
|24|T|No separate holdout or independent numerical labels.|Freeze synthetic examples and retain failures.|
|25|T|Source agreement cannot establish independent origin or authenticity.|Use “extracted” and require external validation.|
|26|U|Animated pipeline stages run after HTTP returns.|Show the actual tool inputs and outputs.|
|27|E|Compose publishes port 8000 on all interfaces by default.|Bind the demo to loopback. Keep public hosting static.|

## Choice and cost

Serve only `public/` at an HTTPS origin. Use plain JS and the original repository's no-build UI approach. No remote runtime, external font, provider token, model or telemetry in the decision path. Keep original FastAPI, graph, rules, dashboard, dark mode, shortcuts and provider integration accessible locally. The v2 browser and Python functions have a shared contract and different runtimes. Compare complete outputs and exceptions using the same fixtures. Reuse v1's capped payout policy, with a stricter, label-based parser and fail-closed routing. The simplified cases do not reproduce every v1 risk weight. A browser interpreter would download Python before the first interaction. A free backend adds cold starts, public state and abuse controls. The reversible cost of this choice is maintaining parity.

```mermaid
flowchart TD
  A["Seed, editor or local text / JSON"] --> B["Validate and screen"]
  B -->|flag| Q["Exclude record and escalate"]
  B -->|eligible| C["Extract typed facts"]
  C -->|incomplete| R["One alternate parse"]
  R --> V["Verify spans and reconcile"]
  C -->|complete| V
  V --> F["Integer fen and routing policy"]
  F --> H["Simulated review, local history"]
  Q --> H
  P["Python reference"] -. fixture parity .-> F
  L["Original local FastAPI"] --> D["Original rules and graph"]
  D --> N["Optional narration with fallback"]
```

## Backlog, gates and non-goals

|Order|Deliverable|Decision test|
|---|---|---|
|P0|Legacy correction|Replay original three cases, outage and obsolete approval.|
|P0|Public engine|Add a credit, challenge tolerance, edit a quote and reproduce the deductible test. Verify every fact against a span.|
|P0|Safety|Hold missing evidence, escalate contradictions, make invalid edits atomic, remove stale approval, quarantine flagged text.|
|P1|Product|Switch EN/中文, open a raw trace, reject with an alias, change the economic case to a loss, reset on mobile.|
|P1|Release|Separate held-out tests, clean browser and cached reload, scans, video, release evidence and signed-out smoke run.|
|Later|Real pilot only|Authenticated maker-checker workflow, signed upstream records, redaction, immutable retention, ERP integration, calibrated extraction and locale testing. No transaction execution or autonomous adjudication in this release.|

## Threat model

- **Untrusted evidence and reviewer-entered fields.** Treat all content as data. Escape text, bound input, validate types and field names, never execute document instructions. Pattern detection misses paraphrases and can block legitimate examples. A forged but plausible number still needs an external check.
- **Stale or shared state.** Derive results afresh after edits. Reset clears that working case. Local history and aliases are illustrative and editable via browser controls. Neither a user identity nor an independent audit authority exists here. Close shared sessions. Use fictional data only.
- **Provider or logging exposure.** No provider configuration in the static bundle. Keep live keys in local environment variables. Provider transport can incur costs and disclose summaries. Keep disabled for demonstrations. No production secrets, bid material or client records. Hosting infrastructure still receives request metadata.
- **Denial of service and corruption.** Bound document count, file size, parsed facts and retries. Preserve last valid state on validation errors. Cached shells can be evicted. A first visit needs network. A compromised hosting origin can replace the client. Review the commit and publish only approved static assets.
- **Economic overstatement.** Operational volumes, minutes, rates and realisation fractions are hypotheses. Time measured on this device is a technical observation. Require a shadow trial before using any value for budgeting.
