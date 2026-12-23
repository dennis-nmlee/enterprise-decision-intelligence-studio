# EDIS · Enterprise Decision Intelligence Studio | 企业智能决策工作台

**[Try Live Demo / 体验在线演示](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/)**　·　**[Watch 90-second demo / 90秒演示](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/watch.html)**　·　**[View architecture, source code and test evidence / 查看架构、源代码及测试证据](docs/ACCEPTANCE.md)**

A supplier invoices **¥46,800**. Purchasing ordered **¥45,000**. The warehouse accepted **¥45,000**. The supplier mentions express freight. Who agreed to the extra ¥1,800?

采购订单与收货金额都是 **45,000 元**，供应商却开了 **46,800 元**的发票。加急运费由谁批准？可以放宽容差，也可以要求供应商出具贷项通知单。两者对实际应付金额的影响不同。打开演示即可核对来源、调整规则、重算和模拟复核。

![Invoice, receipt and order with the original amount highlighted](screenshots/v2-invoice.png)

## Challenge the recommendation in three minutes

1. Select the receipt and invoice in **Evidence**. The highlight is the exact text used for the calculation. It cannot establish document authenticity.
2. In **Rules**, raise tolerance from 100 to 2,000. Apply. The review route changes. The ¥1,800 difference remains.
3. Restore defaults. Return to **Evidence** and try the illustrative matching credit. Inspect its editable text and save. The net drops to ¥45,000 and the variance to zero. In a real review only the supplier could issue that record.
4. Inspect **Tool trace**. Open the retry and calculation. Under **Review & history**, choose an alias and record a reason. Edit the evidence again. The sign-off must reopen.
5. Try **Business case → Test zero savings**. First-year net goes from +¥24,000 to −¥120,000 under the sample assumptions. Neither is a realised saving.

**中文路径**　切换中文，核对验收单与发票原文。在「规则」把容差改为 2,000 元，观察差额仍然存在。恢复默认值，在「证据」中试加模拟贷项，保存后核对净额。在「工具调用」检查重试和计算，在「复核与记录」填写理由。再修改证据，原复核自动失效。最后在「商业测算」把收益兑现比例降至零。

The public version has no sign-in, model bill, client upload endpoint or external asset dependency. It uses a **deterministic tool controller**. A failed first parse can trigger one alternate parse. Code verifies source spans, reconciles conflicts and calculates integer fen. The local FastAPI application retains optional model narration. A live model has no authority over money. No model quality claim is made.

| Try another case | What to test |
|---|---|
| Minor damage | Change deductible from ¥1,000 to ¥4,000 on a ¥4,800 quote. Payout changes from ¥3,800 to ¥800. |
| Disputed motor claim | Inspect the isolated email. Its attractive ¥1 quote cannot enter the calculation. Two competing quotes remain. Approval is blocked. |
| Refund complaint | Identify the regulatory reference. Distinguish a goodwill coupon from the refund itself. |
| New case | Enter a labelled field, paste a fictional note, or import a UTF-8 TXT or JSON document. Remove a required field and watch the case stop. |

## What the parser understands

The timeline orders **supplied document dates**. Use one transaction per case. Each supported amount belongs on a separate line or between vertical bars. Supported examples include `PO: 1200`, `验收金额：1200 元`, `Invoice: CNY 1200.80`, `Credit: 0.80`, `维修报价：4800元` and `Refund: 900`. Text outside the labelled fields is context. Unsupported or ambiguous fields can require intervention. A valid field can coexist with misleading prose. Reconcile dates, units and reference IDs yourself.

A JSON upload has exactly these three fields. Save after previewing the draft. No images, PDFs, OCR or email attachments are parsed. The older local examples include **prefilled** text.

```json
{"title":"Fictional delivery","date":"2026-11-18","text":"Receipt: 1200.80"}
```

Use fictional data only. The editor accepts at most 48,000 bytes per file, 12,000 characters per record and 32 records per case. Browser state is tab-local and untrusted. Reset clears that case, including its history. Previously cached assets can permit offline reload. Hosting infrastructure receives ordinary request metadata. No authorization, ledger write or financial transaction occurs.

## Run or audit locally

For the static workbench, serve `public/` with any static server or open `public/index.html` directly. Offline reload via service worker needs localhost or HTTPS. For the original application, the new optional Python endpoint and the workbench together, start in this checkout using Python 3.12.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r server/requirements.txt -c server/constraints-py312.txt
cd server
EDIS_MODE=offline python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit [the studio](http://127.0.0.1:8000/studio/), [the original application](http://127.0.0.1:8000/) or [local API documentation](http://127.0.0.1:8000/docs). Alternatively use `docker compose up --build` at the repository root. The stateless local route `POST /api/v2/analyze` takes the same input as [Studio.analyze](public/engine.js). The public build never calls this endpoint.

The original graph, seeded case packs, dashboard, audit chain, command palette and rule editor remain in [web/](web/). For a privately operated narration test only, configure the server environment using [.env.example](.env.example). Keep live mode disabled unless you intend to contact a provider. Use an approved HTTPS endpoint or loopback. A provider can charge you. Responses are unverified prose. Offline fallback is labelled. This release made no live model calls.

## Engineering evidence

- [Shanghai carrier results and mainland browser tests / 上海三网及大陆浏览器实测](docs/PUBLISH.md)
- [Acceptance, reproduction commands and release status](docs/ACCEPTANCE.md) · [Architecture, risks and ranked audit](docs/DECISIONS.md) · [Hosting and Shanghai role research](docs/RESEARCH.md)
- [Browser controller](public/engine.js) · [Python reference](server/app/engine/studio.py) · [Decision workspace](public/app.js) · [FastAPI](server/app/main.py)
- [Held-out evaluation](evaluation/README.md) · [Original replay](docs/legacy-check/README.md) · [Browser checks](qa/journeys.py) · [Security checks](docs/security-results.txt)
- [Business case, release notes and interview questions](docs/RELEASE.md) · [Original README retained for comparison](docs/README-v1.md) · [Mobile 中文](screenshots/v2-phone-zh.png) · [Bilingual video file](media/edis-90s.mp4)

Licensed under [Apache-2.0](LICENSE). Synthetic portfolio demonstration. All amounts and operating assumptions are fictional.
