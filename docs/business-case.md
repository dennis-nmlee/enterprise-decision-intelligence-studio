# Business Case — Enterprise Decision Intelligence Studio (EDIS)
# 企业智能决策工作台 · 商业立项书（一页纸）

**Audience**: CEO / COO / Head of Claims & Operations · **Prepared by**: Dennis Lee · **Status**: Open-source reference implementation (demo)

---

## English

### The problem
Complex case decisions — insurance claims, customer complaints, service investigations — fail in the same three places:

1. **Evidence is fragmented.** Facts sit across emails, PDFs, photos and core-system records. Nobody can see the whole picture, so decisions rest on whoever read the most documents.
2. **Judgment is unexplained.** When a payout or resolution is decided, the reasoning (and the math) is buried in individual heads. Auditors, regulators and customers cannot be shown *why*.
3. **Operational cost is opaque.** Leadership sees headcount and cycle time, but not the cost per case, the bottleneck stage, or the savings an AI-assisted process would actually produce.

### The solution
EDIS is a bilingual (EN/中文) decision-intelligence platform that:

- Ingests case documents (email, PDF, image OCR text, structured records, notes);
- Extracts facts and reconstructs a **timeline**, flagging conflicts and missing evidence;
- Orchestrate specialized AI agents (document, investigation, process, compliance, recommendation) over an **evidence map** where every finding links to its source — clearly separating **verified facts, AI inferences and unknowns**;
- Combines AI reasoning with **deterministic business rules and calculations** (risk scores, payout formulas) — the model never does arithmetic;
- Enforces **human approval gates** for consequential decisions, with a hash-chained **audit trail**;
- Shows the **operational dashboard**: stage times, bottlenecks, workload, cost per case, savings and ROI — with every simulated assumption labelled and adjustable.

### Why now / why this design
- Agentic AI is entering enterprise decision workflows, but buyers distrust black boxes. Evidence traceability + human gates is the credible adoption path in regulated industries.
- The same engine covers claims **and** complaints — one platform, multiple P&L lines.
- Runs fully offline with a deterministic simulated provider: zero API cost to demo, zero data egress, and a pluggable OpenAI-compatible interface for any China-accessible or self-hosted model (DashScope, DeepSeek, vLLM, Ollama).

### Financial snapshot (simulated baseline, adjustable in-app)
| Metric (30-day baseline, fictional) | Motor claims | Complaints | Total |
|---|---|---|---|
| Cases / month | 420 | 910 | 1,330 |
| Avg handling time | 366 → 241 min | — | −34% |
| Monthly labor saving | — | — | ¥107k |
| Implementation / run | — | — | ¥180k one-off / ¥9k per month |
| Payback | — | — | **1.8 months** |

*All baseline numbers are fictional and adjustable in the dashboard. Full model: `docs/roi-model.md`.*

### What we are asking
Use this open-source implementation as the reference design for a proof-of-value: 1 complex scenario, 4 weeks, existing team, no new licences.

---

## 中文

### 问题
复杂案件决策——保险理赔、客户投诉、服务调查——在三个环节反复出错：

1. **证据碎片化**：事实散落在邮件、PDF、照片与核心系统记录中，决策取决于谁读的材料最多。
2. **判断不可解释**：赔付或处理方案定了，理由与计算过程却埋在个人经验里，无法向审计、监管与客户展示“为什么”。
3. **运营成本不透明**：管理层看得到人数与时效，却看不清单案成本、瓶颈环节，以及 AI 辅助流程究竟能省多少。

### 解决方案
EDIS 是一个中英双语的企业智能决策平台，具备：

- 多类型材料导入（邮件、PDF、图片 OCR 文本、结构化记录、笔记）；
- 事实提取与**时间线重建**，自动标记矛盾与缺失证据；
- 专业化 AI 智能体协同（文档、调查、流程、合规、建议），所有发现都挂在**证据图谱**上并链接原始出处——清晰区分**已验证事实、AI 推断与未知项**；
- AI 推理与**确定性业务规则及计算**（风险评分、赔付公式）结合——模型从不做算术；
- 重大决策强制**人工审批门禁**，全程哈希链**审计日志**；
- **经营看板**：环节耗时、瓶颈、工作量、单案成本、节省额与 ROI——所有模拟假设均明确标注且可调整。

### 财务概览（模拟基线，应用内可调）
月度人力节省约 ¥10.7 万，实施成本 ¥18 万、月运行 ¥9 千（自托管开源模型、零外部 API 支出），**回本周期约 1.8 个月**（模拟假设，详见 `docs/roi-model.md`）。

### 立项建议
以本开源实现为参考设计，启动一个“复杂场景 + 4 周 + 现有团队 + 零新许可”的概念验证。
