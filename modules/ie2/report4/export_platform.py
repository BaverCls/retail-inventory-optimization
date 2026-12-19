"""Export the already executed IE-2 replay from its dedicated output directory."""

import json
from pathlib import Path

import pandas as pd
import sim


def performance(row):
    return {
        "visits": int(row["visits"]), "refills": int(row["refills"]),
        "fill_rate": float(row["fill_rate"]), "lost_sales": float(row["lost"]),
        "net_contribution": float(row["net_K10"]),
    }


def export():
    provenance = json.loads(Path("input_provenance.json").read_text(encoding="utf-8"))
    allocation = pd.read_csv("alloc_tab.csv").set_index("pid").loc[sim.pids]
    comparison = json.loads(Path("alloc_info.json").read_text(encoding="utf-8"))
    # results.pkl must be the local output of this project's step3.py.
    results = pd.read_pickle("results.pkl")
    schedules = []
    for label, days in {
        "1/wk Mon": [0], "2/wk Mon-Thu": [0, 3], "3/wk Mon-Wed-Fri": [0, 2, 4],
        "5/wk Mon-Fri": [0, 1, 2, 3, 4],
    }.items():
        slots = allocation[f"dp_{label}"].to_numpy()
        capacity = sim.P.cap_phys.to_numpy()
        targets = slots * capacity
        period = 7 / len(days)
        thresholds = sim.reorder_levels(period, S=targets)
        metrics = comparison[label]
        if not metrics["same"]:
            rate = len(sim.schedule(days)) / sim.H_WEEKS
            _, greedy = sim.greedy(sim.value_table(rate, sim.P.cap_phys, tb=1e-4), sim.C_SLOTS)
        else:
            greedy = slots
        products = [
            {
                "product_id": pid, "name": sim.P.loc[pid, "name"], "abc": sim.P.loc[pid, "abc"],
                "observed_slots": int(sim.P.loc[pid, "obs_slots"]),
                "dp_slots": int(slots[i]), "greedy_slots": int(greedy[i]),
                "capacity": int(capacity[i]), "reorder_point": int(thresholds[i]), "target_stock": int(targets[i]),
            }
            for i, pid in enumerate(sim.pids)
        ]
        schedules.append({
            "visits_per_week": len(days), "weekdays": days, "review_days": period,
            "dp_objective": metrics["dp"], "greedy_objective": metrics["greedy"],
            "observed_objective": metrics["obs"], "products": products,
            "performance": performance(results.loc[f"F {label} | DP slots, (R,s,S)"]),
        })
    bundle = {
        "forecast_run_id": provenance["forecast_run_id"], "handoff_sha256": provenance["handoff_sha256"],
        "submitted_inputs_sha256": provenance["submitted_ie2_inputs_sha256"],
        "baseline": performance(results.loc["S0 operator (historical replay)"]), "schedules": schedules,
    }
    Path("platform_plan.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    export()
