# EDIS v2 · Release acceptance | 验收记录

**24 December 2026, UTC+8** · [Live case](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/) · [90-second recording](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/watch.html) · [Architecture and 27 ranked findings](DECISIONS.md) · [Browser code](../public/) · [Python policy](../server/app/engine/studio.py) · [Commercial assumptions](RELEASE.md)

**Decision.** Ready for a fictional portfolio walkthrough. The anonymous public path, changes to evidence and policy, escalation, local review and economic downside were exercised. Six Shanghai broadband checks received the expected title and two mainland browser loads rendered the invoice. [Delivery results and limitations](PUBLISH.md) include failures elsewhere. Payment authority and accuracy on real documents remain unverified.

**中文结论**　公开链接已在云端浏览器完成匿名操作。调整容差后差额仍在，添加模拟贷项后差额归零。实测范围包括本地重算、证据定位、人工复核模拟、故障回退与投资回报压力测试。上海三家运营商共六个家庭宽带节点均返回正确标题。大陆同一测试节点的 Chrome 和 Edge 均显示发票界面。尚未验证实体手机、微信、生产权限或真实单据准确率。

The [GitHub Actions run for the tested revision](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/actions/runs/51402473767) independently passed Python tests, parity and baseline replay, browser checks and packaging.

## What was tested

| Gate | Result | Evidence |
|---|---|---|
| Original revision | 38 tests. Three real browser paths reached HTTP 200 for review. Mock timeout was HTTP 500. Stale approval was accepted. Two facts came from quarantined material. | [API before and after](legacy-check/README.md) · [v1 browser](verification/legacy-browser-base.txt) |
| Upgraded application | 116 passed, two dependency deprecation warnings. Preserved all v1 assertions, replaced a test name with a fictional alias. The original dashboard and all three case packs remain usable. | [pytest](verification/pytest.txt) · [upgraded browser](verification/legacy-browser-upgrade.txt) |
| Contract checks | 7 development and 48 held-out examples passed in Python, Node and Chromium. Of the 48, 36 were business records and 12 were validation failures. 80 spans checked. 18 retry paths. 30 repeats per input and runtime. | [Evaluation method](../evaluation/README.md) · [labels](../evaluation/cases.py) · [JSON results](../evaluation/results.json) |
| Financial comparison | Original motor amounts matched 3/8 adapted examples. Both v2 engines matched 8/8. Legacy requires more paperwork, so action counts across the two policies are not comparable. | [Raw comparison](verification/evaluation.txt) |
| Resilience | Timeout and connection faults each triggered one attempt, HTTP 200, explicit offline fallback and ¥3,800. Stale approvals now return 422. No facts from the quarantined email entered the new analysis. | [Fault harness](../evaluation/run.py) · [replay](legacy-check/upgraded-api.txt) |
| Browser | 91 assertions across 1440×1000 and touch-emulated 390×844 with additional Chinese layout checks at 320, 360, 768 and 1024 pixels. Covered creation, edit, import, rejection, limit escalation, approval, refresh, corrupt session, cached offline refresh, prior-payment checks and reset. | [Run](verification/browser.txt) · [harness](../qa/journeys.py) · [mobile](../screenshots/v2-phone-zh.png) |
| Accessibility | Eight axe-core 4.14.1 runs with zero violations on the selected WCAG A/AA rules. Background chevrons caused incomplete automated contrast checks on select fields. Declared foreground on white calculates to 14.64:1. Keyboard focus and Escape checked. No screen reader or conformance audit. | [Contrast follow-up](verification/contrast.txt) · [script](../qa/contrast.py) |
| Security | Bandit and Ruff S returned zero issues. pip-audit found no reported advisories across 21 installed application and test dependencies. Offline secret scan found no unresolved candidates in scope. No assurance against every attack or compromised origin. | [Report, pins and scope](security-results.txt) · [defensive checks](../qa/security.py) |
| Recording | 90.000 seconds, 2,160 H.264 frames at 24 fps, 1440×992, 18 bilingual cues, no audio. A real Playwright session drove the recorded page. Confirmed playback and 90-second duration at the public link. | [Media probe](verification/recording.txt) · [captions](../media/captions.srt) · [script](../qa/record.py) |

The release is based on [6057ff1](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/commit/6057ff179f56e8568a41a67b6b633536ed880575). The clean GitHub checkout under test was [abcfc9a](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/commit/abcfc9ae7319db5ffb35bdf48116833399f4a13b), Git tree `644063d7a0dee33b983c3e91fef8d8b7d00ec49e`. Publication recreated the local commits through the authorized GitHub connection. Commit metadata differs. Each tree was compared with its local source before moving the branch. The evidence commit adds reports and reproduction material.

## GitHub Pages

[Published release fef4bb5](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/tree/fef4bb53aeedd8ea8108148ac864b78868cb8032) is the primary demo. All ten deployed files matched the package. A separate automated cloud Chrome journey took 35.953 seconds from the first interaction to the Chinese downside calculation. The clock excludes navigation. The video played to 90 seconds. See the [network evidence and full test scope](PUBLISH.md).

## Earlier hosting trial

The public audience was set to anyone with the URL. In a fresh cloud Chrome tab, the live site opened directly on AP-2048 without an account prompt. Starting at the first interaction, the automated operator checked the receipt, applied ¥2,000 tolerance, restored defaults, saved the illustrative credit, checked seven tool calls, signed as Reviewer-01, set realised savings to zero and switched to Chinese in **36.866 seconds**. Reset restored +¥1,800. The separate film played with both caption lines. This timing excludes cold navigation and does not measure human comprehension. There has been no hiring-manager study.

The default six application files total 74,388 bytes before hosting and transport. A separate cookie-free HTTPS check retrieved all ten packaged resources. [Asset comparison](verification/public-assets.txt) records the fetched size, SHA-256 and byte equality. The host adds an inline Cloudflare check to the HTML. The JavaScript, CSS, service worker, icon, recording, captions and licence matched. The app contains no third-party runtime asset, paid endpoint or model key. Hosting can process request metadata. No paid service was activated. Anonymous viewing remains subject to provider availability and terms. See [hosting alternatives and Shanghai job evidence](RESEARCH.md) and [Pages migration](PUBLISH.md).

## Timing, memory and cost

Linux x86-64, Python 3.12.16, Node 24.24.0, Chromium 158.0.8127.0 and Playwright 1.62.0. The local server test used a fresh context for each viewport. Uncached loopback renders were 268.5 ms on desktop and 142.3 ms in touch emulation. These two observations do not predict network performance.

| Runtime | Warm p95, 1,080 valid calls | Memory observation |
|---|---:|---:|
| Python | 0.14046 ms | 9,206 bytes, traced peak during a separate pass |
| Node | 0.09852 ms | 2,703,104 bytes sampled heap growth |
| Chromium | 0.1 ms | 2,553,336 bytes sampled heap growth |

Chromium clock granularity can report zero. A separate batch of 3,600 calls took 59.8 ms. Heap growth includes harness overhead and garbage collection. These figures are not total process memory. The browser engine generated zero network events during offline replay and incurred zero model charges. The operating model is simulated, including all business costs.

## Independent challenges

Separate coding agents challenged the implementation and the release owner reran the tests. The reviews represent technical viewpoints, with no external human endorsement.

| Reviewer | Challenge and resolution | Residual limit |
|---|---|---|
| Shanghai hiring manager | The original narration implied more autonomy than the source supported. The product labels local rules, shows a genuine conditional retry and makes the commercial case first. | No public language model, no claim of real deployment. |
| Software architect | Repeated credits, retracted invoices, stale rules and corrupt persisted state caused misleading or unavailable results. The updated code blocks or recovers these cases. 3,850 additional grammar combinations check runtime agreement. | Two ports can share a mistaken assumption. Inspect [the engine review](ENGINE-REVIEW.md). |
| Business owner | A prior-payment warning initially passed a matched invoice. Added EN/中文 holds. Removed stale notifications after case changes. The model loses ¥120,000 at zero conversion. | No bank or ledger integration. One text record can provide several fields. Verify independence manually. |
| Security and privacy | Quarantined data affected the old pipeline and provider errors leaked text. Isolate full records, restrict prompts to counts and flags, use inert text and block stale approval. | Heuristic screening is partial. Browser history is mutable. Local FastAPI is single-user only. |

**Failures retained in the record.** The old timeout and stale review are reproducible. Early browser harness failures came from counting hidden dialog elements and a CSP-incompatible wait predicate. Selectors and waits were corrected without weakening the policy. The initial system Chromium launcher lacked its binary. The release run used an explicitly selected Chromium executable. A subsequent mainland test exposed the first host’s block page and prompted the move to GitHub Pages. No physical iPhone, Safari, Docker build or live model account was tested.

## Reproduce

From the checkout root, use a clean Python 3.12 environment and Node 24. Commands below use a Playwright-managed browser. For the recorded environment, CHROMIUM pointed to a separately installed Chromium 158.0.8127.0. The axe script was supplied locally from the pinned package. Remove output files or use a fresh checkout for a clean working-tree flag.

```sh
python -m pip install -r server/requirements.txt -c server/constraints-py312.txt
python -m pip install playwright==1.62.0 bandit==1.9.4 ruff==0.17.8 pip-audit==2.10.1 detect-secrets==1.5.0
python -m playwright install chromium
npm install --prefix ../qa-deps --ignore-scripts --no-audit --no-fund axe-core@4.14.1
python evaluation/run.py --browser --baseline --save evaluation/results.json
python -m pytest server/tests -q
python qa/journeys.py --axe ../qa-deps/node_modules/axe-core/axe.min.js
python qa/contrast.py --axe ../qa-deps/node_modules/axe-core/axe.min.js
python qa/security.py
python docs/legacy-check/replay.py
python qa/record.py --check
python qa/package.py ../edis-static
```

For legacy browser reproduction use a fresh disposable EDIS_RUNTIME_DIR with the local server on port 8054 and run `python qa/legacy.py http://127.0.0.1:8054`. It writes simulated reviews. Add `--capture` to the journeys command for screenshots. Remove `--check` from the recording command for the film, with FFmpeg, libass and CJK fonts installed. Test execution time and generated media bytes will vary.
