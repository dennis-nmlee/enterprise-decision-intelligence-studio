# Why run the investigation in the browser?

**Decision for the public demo, 24 December 2026** · Keep the complete decision path on the visitor’s device. Use a static HTTPS host with relative asset paths. Retain FastAPI for separate local exploration. No model account, remote inference, visitor credentials or server-side case database belongs in the public path.

**决策依据** · 首选浏览器本地运算。首次访问仍需联网。访客可核对原文、改规则、重算并质疑投资回报。网页托管方能看到访问请求，演示只使用虚构数据。[上海及大陆测试结果](PUBLISH.md)只代表测试当时的网络情况。

## Which alternative survives a cold visit?

Engineering assessments below cover the proposed designs. Provider limits come from their own documentation, checked on the date above. This comparison contains no cross-host timing benchmarks.

| Criterion | Browser JavaScript on GitHub Pages | FastAPI on Render Free | Hybrid static assets + optional Cloudflare Worker |
|---|---|---|---|
| First use and recalculation | Download UI, samples and code from one origin. Recalculate without a round trip. | First analysis after idle can spend about a minute restarting. Repeated edits depend on API latency. | Core calculation stays local. A second, remote check adds a round trip and needs a timeout. |
| Offline | An open tab can keep computing. Offline reload requires a previously installed cache that the browser retained. | No fresh analysis during an outage. | Local analysis survives. Remote check is unavailable. |
| Mainland China | One initial origin at risk. Bundle every essential asset. | Network dependency on every analysis. A dropped request interrupts the decision. | Core has the same initial risk as static hosting. Remote functions add a second failure mode even behind the same origin. |
| Reproduction | Match engine, fixture and rule revision. Compare normalized results against Python before release. | One Python implementation. Pin dependencies and isolate cases between visitors. | Capture both build IDs and stub timeouts, HTTP errors and disagreements. |
| Maintenance | Test both implementations and watch for parser, currency and rounding drift. | Reuse Python, operate an API and manage upgrades, quotas and concurrency. | Maintain two runtimes, deployment order, interface versions and fallback semantics. |
| Trust boundary | No case upload required. The visitor controls client history, so it cannot establish identity or prove compliance. | Host receives evidence. Public writes require session isolation, input limits, deletion policy and abuse controls. | A remote check expands the data boundary. Restrict it to fixture IDs and public rule versions, with no model credentials. |
| Expected recurring cost | USD 0 for this public portfolio within Pages limits. No per-analysis charge. | USD 0 within shared allowances. Overage can trigger a bill or suspension. | USD 0 under Workers Free limits without paid bindings or external services. |
| Portability | Copy static files to another approved HTTPS origin. | Move Python container to another host and revalidate state, ingress and logging. | Static files move easily. Replace provider-specific bindings and routing. |

A fourth option is [self-hosted Pyodide](https://pyodide.org/en/stable/usage/working-with-bundlers.html). It could reuse pure Python functions but adds interpreter download, initialization and package compatibility work. It does not turn FastAPI storage, identity or network services into local browser facilities. Reconsider if parity maintenance outweighs the mobile startup cost, after measuring both on target devices.

## Cost and publication checks

- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) cover public repositories on GitHub Free. The published site is limited to 1 GB, with a soft 100 GB monthly bandwidth limit, a 10-minute deployment timeout and a soft 10 builds per hour except for custom Actions publishing. Keep the recording outside the initial download. This is an educational portfolio with fictional data. Pages excludes commercial SaaS and commercial transaction sites.
- [Publishing](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) requires an enabled source. A maintainer or admin can select a branch root, its `/docs` directory or a custom Actions workflow. Publish only the intended static assets. [HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https) is automatic for new github.io sites. [Standard public-repository runners](https://docs.github.com/en/billing/concepts/product-billing/github-actions) are free. Avoid larger runners and paid storage. [Pages records IP addresses](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection), including for signed-out visits.
- [Render Free](https://render.com/docs/free) shares 750 instance hours per workspace per calendar month. Services sleep after 15 idle minutes. Restarts discard local file changes. With payment details, excess bandwidth can incur charges and build overages can be billed subject to applicable limits. Without a payment method these limits can suspend services or disable new builds. A single cold start could use roughly one third of the three-minute visit.
- [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/) and [limits](https://developers.cloudflare.com/workers/platform/limits/) give 100,000 dynamic requests per day and 10 ms CPU per invocation on Free. Direct static asset requests are free and unlimited. The compute allowance does not include external model fees.

## Mainland access remains a separate acceptance test

[See the actual GitHub Pages tests and previous host failure](PUBLISH.md). Repeat the following checks after host changes.

[Cloudflare’s China Network](https://developers.cloudflare.com/china-network/) describes cross-border latency and reliability risks. Its in-country service requires a separate Enterprise subscription and domain filing or licensing. Free global hosting provides no evidence of Shanghai reachability. [Alibaba Cloud browser monitoring](https://www.alibabacloud.com/help/en/cms/cloudmonitor-1-0/user-guide/overview-of-browser-detection) is usage-billed and was excluded from the zero-spend plan.

Use an ordinary Shanghai mobile connection and a separate fixed line. From a clean, signed-out browser, load the actual public URL, open a source, edit evidence, change a threshold, review the outcome and reset. Repeat in Chinese. Record date, carrier, device, browser, revision, failures, time to interaction and time to finish. Check refresh separately after disconnecting. A successful local run, HTTP 200 or throttled network simulation cannot establish this result. If reachability fails, keep the same static build and test another approved origin before printing a CV link.

## What a Shanghai reviewer should be able to test

These are design inputs from employer-posted descriptions retrieved on 24 December 2026. SAP and Roche descriptions were available via indexed employer pages. Hiring status can change. The checks are project-specific interpretations, independent of the employers.

| Employer and role | Requirement from the posting | Observable challenge |
|---|---|---|
| [SAP Solution Advisor Expert, BAIP AI, REF4536M](https://jobs.sap.com/en/jobs/744000164747060/solution-advisor-expert-baip-ai-expertise/) · Shanghai among listed cities | Customer discovery, rapid AI-assisted prototyping, executive value discussions and Chinese/English fluency | Switch language during a commercial exception. Ask what evidence would change the decision. Change it live and explain the new amount in one sentence. |
| [Amazon Global Seller Supply Chain, principal AI product role, 10607918](https://atoz.amazon/en-us/jobs/job/10607918) · Shanghai | Connect separate capabilities across a workflow, own a roadmap and optimize operating cost | Trace one disputed figure from document through rule and review. Challenge volume or cost until the investment loses money. Identify what remains outside the product. |
| [Roche Business Consulting & Implementation Lead, 202610-127581](https://careers.roche.com/global/en/job/202610-127581/-Sr-Business-Consulting-Implementation-Lead) · Shanghai | Redesign operating models with agentic workflows, govern cross-functional work and manage adoption | Remove a necessary record. Identify the blocked step, responsible reviewer and evidence required to resume. Name a pilot metric and a condition for stopping rollout. |

A working prototype can demonstrate these choices. It cannot establish language proficiency, customer adoption, production scale or realized savings.
