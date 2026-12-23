# What the engine actually got right · 引擎评测

The original motor pipeline treated a range of CNY 2,230 to 3,310 as one usable quote. It returned CNY 1,230 after the deductible. In [H32](cases.py), Studio leaves the amount unknown and requests a usable figure. In H31 an embedded instruction sits alongside a cheap quote. The new engine excludes that whole record and escalates. Its CNY 5,250.45 remains a preview.

**48 of 48 held-out checks passed on the first full three-runtime run.** These are small synthetic contract checks. They give no estimate of field accuracy, fraud detection or savings. A parser can recognize every label in this set and still misunderstand an actual invoice.

**中文摘要**　首轮对照测试中，48 个独立编写的留出样例均通过。36 个业务样例覆盖金额、路由、歧义和材料缺失，另有 12 个非法输入样例。逐条核对了 80 个原文片段。原版在两次模拟服务中断时均返回 HTTP 500，新版均切换到明确标示的离线摘要。测试仅验证虚构材料和约定格式。真实业务准确率、实际节省及中国大陆访问质量仍需单独验证。

## Evidence and scope

| Gate | Observed result |
|---|---|
| Development | 7 checks, including one invalid adjustment. Kept separate from the counts below. |
| Held-out business records | 24 invoice, 8 motor and 4 complaint cases. Expected routing was 10 ready, 14 escalate, 8 hold and 4 review. |
| Evidence | 80 accepted source spans checked against original documents. 18 cases used the single retry. Three invoice records and one motor record contained quarantined material. |
| Held-out rejections | 5 invalid rule patches, 1 unknown scenario, 2 invalid collections and 4 invalid records. Both implementations rejected them with matching codes. |
| Repeatability and parity | Python reference, Node and offline Chromium compared complete JSON including traces, formulas, sources, routes and errors. Each input ran once plus 30 repeats per runtime. No difference or input mutation was observed. |
| Model loss | The actual FastAPI route received two injected faults through the optional provider. Original HTTP 500 twice. Revised HTTP 200 twice with one attempt per fault, explicit fallback and CNY 3,800 preserved. No model endpoint was contacted. |
| Public engine cost | The offline Chromium test recorded zero engine requests. Zero billable model calls at any token price means zero model spend for that run. Static host transfer and availability are separate. |

[Machine output](results.json) records revisions, SHA-256 digests, environment, command, timing and memory observations, every case result and failures. [Labels](cases.py) were authored from the proposed contract by a separate coding agent and frozen before the first three-runtime evaluation in commit `76ebcccc72ecbe7fda055239f2757ae3ec6beeea`. No labels were relabeled after running. The examples share grammar and assumptions with the developer. There was no independent human annotation. Replays are regression tests. A future accuracy study needs fresh documents and independent adjudication.

## Reproduce from the repository root

Use the Python dependencies in `server/requirements.txt`, a current Node runtime and a Git checkout. The browser probe adds Python Playwright and Chromium. Set `CHROMIUM` to an installed browser executable if it is outside PATH. A full checkout is required for the pinned ancestor comparison.

```sh
python evaluation/run.py --dev
python evaluation/run.py
python -m pip install playwright
python -m playwright install chromium
python evaluation/run.py --browser --baseline --save evaluation/results.json
```

The default run needs neither browser nor historical objects. It includes both provider-failure probes. The script exits nonzero on parity, expected-output, evidence, trace, repeatability, immutability, unexpected browser request or fallback failures. The optional baseline reports historical mismatches without forcing the new implementation to imitate them.

### How to interpret the numbers

- Gold labels specify exact amounts and signed variances in integer fen, including explicit null where no amount is justified. Each fact has a document, field and value. The harness checks the half-open Unicode source span, full ordered timeline, quarantined IDs, conflicting fields, unknown records and missing kinds. It checks for a single retry only when unresolved clauses remain.
- [Historical probe](reference.py) extracts commit `6057ff179f56e8568a41a67b6b633536ed880575` to temporary storage and runs its own imports in a separate process. Motor documents are adapted to original note objects with the same text, coverage and threshold. Invoice matching did not exist. The old complaint engine assumes a fixed refund process. Only the eight motor amounts are compared.
- The original matched **3 of 8** amounts. H25, H26 and H30 exposed whole-yuan rounding. H31 exposed the untrusted quote. H32 exposed the range. The current studio matched **8 of 8**. The historical motor checks also require photographs. All eight sparse records triggered its document request. The studio applies a narrower quote policy, so historical action labels are shown separately. No payment executed.
- Compare each motor row's `original.motor.*.median_ms` with `held.rows.*.python_median_ms`. Both measure 30 warm analyses after one initial call. The original runs a larger pipeline including template narration. The observed timing difference does not isolate an optimization or predict throughput.
- Per-call medians and nearest-rank p95 values exclude rejected records, DOM rendering, I/O and startup. The 36 valid held-out inputs yield 1,080 timed calls per runtime. Chromium rounds its clock. A displayed zero means below resolution. The independent 3,600-call Chromium batch provides a mean including loop overhead. The Python import for the second set uses cached modules.
- Python's `traced_peak_bytes` is the peak of a separate pass measured by tracemalloc. Node and Chromium `sampled_heap_growth_bytes` are sampled maxima above initial heap, including harness allocations and garbage collection effects. They measure different things and omit browser process memory. No physical-phone benchmark is implied.
- The blank browser probe loads the actual published engine file with network transport disabled. It tests computation. Page load, interaction, offline refresh, accessibility and network reachability require separate end-to-end checks. No mainland China result can be inferred from this run.
