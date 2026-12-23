# Transparent ROI Model
# 透明的投资回报模型

**Everything in this model is fictional and adjustable in the running application (Dashboard → ROI panel and stage-time reductions). Nothing here is a measured production result.**

## Inputs (defaults)
| Input | Default | Where to change |
|---|---|---|
| Motor claims cases / 30d | 420 | `server/app/data/ops_metrics.json` |
| Complaint cases / 30d | 910 | same |
| Stage minutes per case | e.g. intake 38, extraction 52, investigation 96… | same |
| Labor cost per hour | ¥60 / ¥55 | same |
| Rework rate | 12% / 9% | same |
| Stage-time reductions | 10%–70% per stage (simulated) | Dashboard UI |
| Implementation cost | ¥180,000 one-off | Dashboard UI |
| Monthly run cost | ¥9,000 (self-hosted open-source models, zero external API spend) | Dashboard UI |

## Formulas (all computed in `engine/dashboard.py`, shown in the UI)
```
minutes_saved_per_case = Σ (current_stage_minutes − future_stage_minutes)
monthly_labor_saving  = minutes_saved_per_case / 60 × labor_cost_per_hour × cases_30d
rework_saving         = (rework_current − rework_future) × cases × current_minutes / 60 × labor_rate
monthly_gross_saving  = monthly_labor_saving + rework_saving   (per scenario, then summed)
monthly_net_saving    = monthly_gross_saving − monthly_run_cost
payback_months        = implementation_cost / monthly_net_saving
first_year_net        = monthly_gross_saving × 12 − monthly_run_cost × 12 − implementation_cost
first_year_roi        = first_year_net / implementation_cost
```

## Default output (baseline numbers, fictional)
- Motor claims: 366 → 241 min/case; complaints: 159 → 91 min/case
- Monthly gross labor saving: **¥106,969**
- Monthly net (after ¥9k run cost): **¥97,969**
- Payback: **1.8 months**; first-year net benefit: **¥995,628**; first-year ROI: **453%**

## Sensitivity (recomputable in-app)
| Scenario | Payback |
|---|---|
| Stage reductions halved | ~3.6 months |
| Implementation cost doubled (¥360k) | ~3.7 months |
| Only the two automation-heavy stages improve (extraction 70%, reconstruction 65%) | ~4.8 months |
| Zero rework benefit assumed | ~2.0 months |

## Why we believe the direction (not the numbers)
- The largest stage-time reductions are assigned to exactly the stages EDIS automates (extraction 70%, reconstruction 65%) — the mapping between product capability and benefit is explicit.
- Rework reduction is capped at 60% of the automation benefit — deliberately conservative.
- Every number is labelled simulated and is adjustable live in front of the audience; the model is a reasoning scaffold for a client's own data, not a claim.
