# Concept Selection Log — benchmarking against the Shanghai job market
# 立项决策记录：与上海岗位市场的对标

**Date**: December 2026 · **Author**: Dennis Lee

## Process
Before building, the flagship concept was benchmarked against four alternative portfolio concepts using live job descriptions for Shanghai enterprise-AI roles (solution consulting / pre-sales / AI product). Sources retrieved during research:

- Siemens Digital Industries Software — *Graph PreSales Solutions Consultant, Enterprise AI & Data (China, Shanghai/Guangzhou)*, job id 511275 (jobs.siemens.com): "customized demos to win accounts", "analyze complex business problems and apply technical solutions", industry domains incl. financial services.
- Accenture — *Gen AI Presales Solution Architect* (accenture.com careers, id 14671213): agentic solutions, "AI economics, including token consumption and cost optimization", "design AI-powered and agentic workflows that deliver measurable outcomes", "present and defend solution strategies to senior client stakeholders".
- Search results (BOSS直聘 / bebee / careers sites): DXC *IT Solution Sales – Insurance Industry (Shanghai)*; China Pacific Insurance AI product roles (Shanghai); 中国大地财产保险 AI 研发岗 (Shanghai); 头部保险集团大模型应用算法工程师 (Shanghai, LinkedIn post).

## Scoring matrix (1–5)
| Concept | Commercial relevance | Differentiation | Technical substance | Demo quality | Feasibility & cost | Total |
|---|---|---|---|---|---|---|
| **A. Enterprise Decision Intelligence Studio** | 5 | 4 | 4 | 5 | 5 | **23** |
| B. RAG "chat with your docs" playground | 3 | 1 | 3 | 2 | 5 | 14 |
| C. LLM cost/token FinOps dashboard | 3 | 3 | 4 | 3 | 4 | 17 |
| D. LLM evaluation / benchmark harness | 3 | 3 | 4 | 2 | 5 | 17 |
| E. Insurance fraud-detection ML model repo | 4 | 2 | 3 | 2 | 5 | 16 |

## Reasoning
- **JD signal**: Shanghai JDs emphasise (1) agentic workflow design, (2) measurable business outcomes with explicit AI economics, (3) executive-ready demonstration ability, (4) cross-industry solutioning. Concept A maps to all four directly; B maps to none beyond baseline familiarity; C maps partially to (2) but not to decision workflows; D signals engineering credibility but not business outcome ownership; E over-indexes on insurance specialisation — the brief explicitly avoids being positioned as an insurance-only specialist.
- **Cost control** (a JD theme and a personal value): A runs offline at zero marginal cost while remaining provider-pluggable — the architecture itself demonstrates AI economics, not just the README.
- **Risk**: A is the most engineering-intensive option. Mitigated by scoping v1 to a deterministic offline core with a clean provider boundary.

**Decision**: build A, insurance claims as flagship + a customer-complaints second scenario to prove cross-industry applicability.
