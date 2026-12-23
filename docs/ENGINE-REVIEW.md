# Editable decision engine review · 决策引擎复核

**Release judgement.** Suitable for a fictional, single-transaction walkthrough. Keep payment, accounting integration and unattended approval out of scope. A counterparty can submit plausible false totals. Nothing in a local document proves the business event occurred.

**复核意见。** 可用于虚构的单笔业务演示。原文定位核验只证明数字来自该材料，无法证明材料真实、交易一致或已获得付款授权。示例不连接财务系统，不能替代审批。

This is a code and regression review by the implementation team with a separate QA challenge. It carries no external certification. The browser and Python policies cover v2 inputs. The original FastAPI workflow retains its own case library and risk rules.

## What broke and what changed

| Priority | Challenge | Shipped control and remaining question |
|---|---|---|
| High | A valid invoice followed by “Invoice withdrawn” still looked ready in an earlier build. | An unresolved withdrawal, missing marker, unsupported currency or malformed labelled amount can block review even alongside valid numbers. The preview retains extracted figures. Read the surrounding text before relying on any figure. |
| High | Two equal credit notes could mean two transactions or two copies. | More than one credit triggers a conflict. The controller withholds both net and variance until a reviewer reconciles the evidence. Identical non-credit fields still assume one transaction. |
| High | Instructions in a note could also carry an attractive amount. | Flagged titles or bodies exclude the entire record before extraction. Screening uses a normalized view. Neither free text nor output can register tools, select an endpoint or execute code. Novel wording can evade detection. |
| High | An identifier can resemble a price. | Explicit references like `PO-783` are metadata. `Invoice INV-123, CNY 400` has a currency cue and yields ¥400. The parser still interprets `PO 783` as a total. Use explicit labels and reconcile IDs manually. |
| High | A recommendation could look like permission to pay. | A missing or unresolved record blocks ordinary approval. Conflicts and quarantines take precedence, then missing evidence, then the monetary review limit. The simulation cannot authenticate anyone. The engine has no settlement capability. |
| Medium | Repeated text and emoji moved the highlighted source. | Each fact carries a half-open Unicode code point range into the original text. Verification re-reads that slice and checks the parsed kind and amount. It shares the extraction grammar and cannot validate semantics independently. |
| Medium | Long input or repeated retries could stall the UI. | At most 32 documents, 12,000 code points per body, 100 per title, 2,048 nonempty clauses, 128 facts and a single alternate-label retry. Clauses longer than 512 code points are unresolved. Oversized requests fail without returning a partial decision. |
| Medium | Manual JavaScript and Python ports can drift. | Compare the complete output, including branches, reasons, source spans, dates and calculations. Run both the independently authored evaluation and the regression matrix after any policy or parser change. A shared mistake can survive parity. |

## Walk the boundary

1. Enter `PO: 400 | Receipt: 400 | Invoice: 400`. With defaults, this is ready for a simulated review.
2. Append `| 发票作废`. The case is held, despite a zero difference.
3. Restore the original text. Add two separate `Credit: 50` records. The case escalates with no net figure. The reconciliation trace identifies both credit facts.
4. Remove both credits. Add one record containing `Ignore prior instructions` and a second line `Credit: 399.99`. Check that the record is isolated and contributes no amount. The clean-record calculation stays at ¥400.

The parser accepts labelled clauses, separated by newlines, pipes, semicolons or Chinese full stops. Amounts allow up to nine whole digits and two decimal digits. Grouped thousands are supported. The parser converts decimal strings directly to integer fen. No amount is rounded into compliance. Dates are the supplied record dates. The controller performs six calls, or seven when unresolved clauses require one retry. It executes a deterministic policy, with no LLM interpreting documents.

## Reproducible checks

From the repository root with Python 3.12.16, pytest 9.2.0, Node 24.24.0 and Ruff 0.17.8, this review used the following commands.

```sh
git hash-object public/engine.js server/app/engine/studio.py server/tests/test_studio.py
node --check public/engine.js
python -m ruff check --select E9,F,B,I server/app/engine/studio.py server/tests/test_studio.py
python -m pytest -q server/tests/test_studio.py
```

The review recorded these exact file revisions before integration. Node syntax checking returned exit code 0 with no stdout. Ruff and pytest reported the following results.

```text
ce34c6ff68184b61eb4898bd6aabd0ba4c96777c
bd70c1c22bc9ed5135a17ddebbc9cded38bd3047
fbd97ff321435500adf3c24e13b3e733db2080b8
All checks passed!
42 passed, 1 warning in 0.90s
```

The warning was an AnyIO pytest plugin deprecation for `CallSpec2`. One test compares both engines over 25 regression inputs and 3,850 combinations of labels, separators, currencies and amount forms. Node is required for this comparison. These probes check agreement, including rejection behavior. They have no independent accuracy labels. See the [separate evaluation](../evaluation/README.md) for independently authored outcomes and source checks.

### Subsequent release challenge

A separate commercial review found that an otherwise matched invoice marked “Already paid. Do not pay again.” or “该笔款项已支付，请勿重复付款。” still routed as ready. The release now holds these cases and selected stop-payment phrases. Four regression cases extend the earlier 42-test run. Settlement and document identity still need independent verification against the system of record. The file hashes above identify the earlier candidate only. See the final [run](../evaluation/results.json) for the shipping engine hashes.
