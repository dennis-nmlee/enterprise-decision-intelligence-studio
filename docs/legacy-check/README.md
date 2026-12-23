# Original API replay and regression check

**24 December 2026, UTC+8.** The original checkout was `6057ff179f56e8568a41a67b6b633536ed880575`. The replay prints a content hash of the specific legacy Python and seeded JSON files so subsequent studio-only commits can be distinguished. The hash excludes the new `studio.py`, tests, UI and docs. All tests use disposable runtime directories. No model account or network is involved.

| Probe | Original | Updated local API |
|---|---:|---:|
| Pytest | [38 passed](baseline-pytest.txt) | [68 passed](upgraded-pytest.txt) |
| API and fixture report | [Original output](baseline-api.txt) | [Updated output](upgraded-api.txt) |
| Analysed seeded cases | 3/3 | 3/3 |
| Small motor payout at CNY 1,000 / 4,000 deductible | 3,800 / 800 | 3,800 / 800 |
| Facts attributed to quarantined email | 2 | 0 |
| Approval after changing rules without rerunning | HTTP 200 | HTTP 422 |
| Simulated live timeout | HTTP 500, error text exposed | HTTP 200, local template and explicit fallback flag |
| Median / p95 per warm analysis, ms | 1.391 / 3.464 | 1.652 / 2.917 |
| Tracked Python peak bytes for a separate three-case run | 136,821 | 129,604 |

The timings cover 30 loops over all three fixtures after warm-up, with nearest-rank p95. They exclude network, UI, disk and server startup. The separate memory probe uses tracemalloc, excludes interpreter startup and does not represent total process memory. A single short run cannot establish a performance improvement. Both suites emitted pytest and Starlette deprecation warnings. Earlier isolated transport tests encountered a missing optional SOCKS transport in this environment. Those tests now remove proxy settings only for a mocked HTTP transport and assert exactly one captured attempt.

## Reproduce from the repository root

Use the versions printed by the API reports for closest reproduction. The first two output files were captured on the unchanged original checkout using `python -m pytest -q` from its server directory and the replay from the root. To repeat while keeping the working branch in place, export an untouched copy.

```bash
baseline=$(mktemp -d)
git archive 6057ff179f56e8568a41a67b6b633536ed880575 | tar -x -C "$baseline"
(cd "$baseline/server" && python -m pytest -q)
python docs/legacy-check/replay.py "$baseline"

(cd server && python -m pytest -q tests/test_api.py tests/test_decision.py tests/test_engine.py tests/test_security.py tests/test_legacy_controls.py)
python docs/legacy-check/replay.py
```

## Interpretation and limits

- The API test uses an in-process FastAPI client. Loading the root checks the static response only. Browser checks are separate.
- Four deterministic checks feed the recommendation logic. The optional HTTP adapter narrates counts, a fixed action code and a review flag. It never sends document text, file names, rule text, IDs or financial amounts. One failed attempt triggers the local template. Structural validation cannot guarantee truthful prose. Real provider quality, network latency and billing remain untested.
- Quarantined content remains visible for review. Its security flag can trigger human review. Its assertions cannot contribute amounts, timeline entries, matching facts, document completeness or investigation signals. Pattern detection is partial. Other untrusted statements can raise investigative concerns but cannot set payable amounts.
- Motor rules v4 flag absent pre-repair photos with 5 points. A post-repair photo alone no longer satisfies that requirement. In the complex sample this replaces the prior 5-point deposit signal sourced only from a quarantined message. The score remains 100. Existing runtime rules remain intact until reset. An edit or reset advances the revision and invalidates matching analyses.
- Reviewer names are simulated. Use fictional aliases such as `Reviewer-01`. Other names are pseudonymized with a process-local key. The log retains comment presence only. One pre-existing test uses a fictional alias in place of a personal name with its assertions unchanged.
- Run a single local process on loopback. The legacy API has no production authentication, isolation or payment capability. Audit and rule files are separate and lack a shared database transaction. The local chain cannot detect truncating a valid suffix or full replacement. Never use client data. Legacy evidence is prefilled text, including simulated OCR. Legacy extraction, whole-yuan formatting and some scenario-specific prompts remain limited to the sample packs.
