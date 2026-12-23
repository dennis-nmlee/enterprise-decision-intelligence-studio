"""Dashboard engine: operational baseline, improvement model and ROI.

Every number is derived from the seeded (fictional) baseline plus
user-adjustable assumptions - and the response labels them as simulated.
The ROI math is plain arithmetic, fully transparent in the UI.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..core.config import DATA_DIR


def load_ops(path: Path | None = None) -> dict:
    return json.loads((path or DATA_DIR / "ops_metrics.json").read_text(encoding="utf-8"))


def compute_metrics(ops: dict, assumptions: dict | None = None) -> dict:
    assumptions = assumptions or {}
    reduction = {**ops.get("stage_time_reduction", {})}
    reduction.update(assumptions.get("stage_time_reduction", {}))
    it = {**ops.get("it_cost_assumptions_default", {})}
    for k in ("implementation_cost", "monthly_run_cost"):
        if k in assumptions:
            it[k] = float(assumptions[k])

    results: dict[str, dict] = {}
    totals = {"monthly_savings": 0.0, "annual_savings": 0.0}
    for key, sc in ops.get("scenarios", {}).items():
        stages: dict[str, float] = sc.get("avg_stage_minutes", {})
        cur_total = sum(stages.values())
        new_stages = {s: round(v * (1 - reduction.get(s, 0.0))) for s, v in stages.items()}
        new_total = sum(new_stages.values())
        cases = int(sc.get("cases_30d", 0))
        rate = float(sc.get("labor_cost_per_hour", 0))
        saved_min_per_case = cur_total - new_total
        monthly_savings = saved_min_per_case / 60 * rate * cases
        # Rework is mostly re-extraction/re-checking: scaled by reduction of those stages.
        rework_now = float(sc.get("rework_rate", 0))
        rework_after = rework_now * (1 - 0.6 * max(reduction.get("extraction", 0),
                                                  reduction.get("reconstruction", 0)))
        rework_saved = (rework_now - rework_after) * cases * cur_total / 60 * rate
        monthly_savings += rework_saved
        bottleneck = max(stages.items(), key=lambda kv: kv[1]) if stages else ("n/a", 0)
        results[key] = {
            "label": sc.get("label", {}),
            "simulated": True,
            "cases_30d": cases,
            "current_avg_minutes": round(cur_total),
            "future_avg_minutes": round(new_total),
            "stage_minutes_current": stages,
            "stage_minutes_future": new_stages,
            "saved_minutes_per_case": round(saved_min_per_case),
            "labor_cost_per_hour": rate,
            "headcount": sc.get("headcount"),
            "monthly_labor_saving": round(monthly_savings),
            "rework_rate_current": rework_now,
            "rework_rate_future": round(rework_after, 3),
            "rework_saving_monthly": round(rework_saved),
            "bottleneck": {"stage": bottleneck[0], "minutes": bottleneck[1]},
        }
        totals["monthly_savings"] += monthly_savings

    implementation = float(it.get("implementation_cost", 0))
    run_cost = float(it.get("monthly_run_cost", 0))
    net_monthly = totals["monthly_savings"] - run_cost
    payback_months = (implementation / net_monthly) if net_monthly > 0 else None
    annual_net = totals["monthly_savings"] * 12 - run_cost * 12 - implementation
    roi_pct = (annual_net / implementation * 100) if implementation > 0 else None
    return {
        "assumptions_label": {
            "en": "SIMULATED ASSUMPTIONS - all inputs are fictional and adjustable",
            "zh": "模拟假设 - 所有输入均为虚构且可调整",
        },
        "scenarios": results,
        "roi": {
            "implementation_cost": implementation,
            "monthly_run_cost": run_cost,
            "monthly_gross_saving": round(totals["monthly_savings"]),
            "monthly_net_saving": round(net_monthly),
            "payback_months": round(payback_months, 1) if payback_months else None,
            "first_year_net_benefit": round(annual_net),
            "roi_first_year_pct": round(roi_pct, 1) if roi_pct is not None else None,
            "it_cost_note": ops.get("labour_cost_note", it.get("labour_cost_note", {})),
        },
    }
