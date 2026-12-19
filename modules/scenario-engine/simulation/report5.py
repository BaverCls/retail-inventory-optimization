"""What-if scenarios for Progress Report No. 5.

Run from modules/scenario-engine:  python -m simulation.report5
Outputs go to outputs/report5/ (``summary.md`` lists the key numbers; the
``scenario_*`` files are the result files for the LLM analyst).

Setup: demand model of Report No. 3 for the 25 products of the August 2008
slot plan, with the Report No. 4 calibration (walk-away probability p and the
common weekend demand level). Every run covers 28 days (four weeks, Monday
start), 1,000 replications, common random numbers.

Scenario groups
A. visit schedule with the current slot plan (6, 5, 3, 2, 1 visits per week)
B. IE-2's slot allocation (knapsack, Dynamic Programming) for each schedule
C. demand level x0.8, x0.9, x1.1, x1.2 (5 visits per week)
D. the observed demand drop after August 2008 (x0.66, x0.51, x0.35) by schedule
E. replenishment rule: fill to par vs IE-2's (s, S) rule, 3 visits per week
F. groups A, B, E again at the ends of the supported p range
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from simulation import data, engine  # noqa: E402
from simulation.report3 import GRID, INK, INK_2, SERIES, _style  # noqa: E402
from simulation.report4 import fit_demand  # noqa: E402
from simulation.scenarios import SCHEDULES, VISIT_COST, ScenarioSpec, allocation_plan, export, run_catalog, with_p  # noqa: E402

MODULE_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = MODULE_ROOT / "outputs" / "report4" / "calibrated_parameters.json"
IE2_ALLOC = MODULE_ROOT / "inputs" / "ie2" / "alloc_tab.csv"
HORIZON = 28
DEMAND_LEVELS = [0.8, 0.9, 1.1, 1.2]
DROP_LEVELS = [0.66, 0.51, 0.35]  # Sep 2008, Sep 2008 - Feb 2009 average, Dec 2008 (Report No. 4, Table 5)
SHORT = {"6/wk Mon-Sat (Friday-night visit)": 6, "5/wk Mon-Fri": 5, "3/wk Mon-Wed-Fri": 3, "2/wk Mon-Thu": 2,
         "1/wk Mon": 1}
IE2_COLUMN = {5: "dp_5/wk Mon-Fri", 3: "dp_3/wk Mon-Wed-Fri", 2: "dp_2/wk Mon-Thu", 1: "dp_1/wk Mon"}
KEY_KPIS = ["fill_rate", "first_choice_fill_rate", "units_sold", "lost_sales", "gross_profit", "net_contribution",
            "visits", "product_refills", "units_restocked", "stockout_product_days", "avg_end_of_day_stock"]


def build_specs(plan: pd.DataFrame, alloc: pd.DataFrame, p: float, reps: int) -> list[ScenarioSpec]:
    def spec(sid, group, desc, shelf, schedule, mult=1.0, reorder=None, allocation="current (Aug 2008)",
             policy="fill to par"):
        sc = engine.Scenario(shelf, name=sid, restock_weekdays=SCHEDULES[schedule], walk_away_prob=p,
                             demand_multiplier=mult, horizon_days=HORIZON, replications=reps, reorder_points=reorder)
        return ScenarioSpec(sid, group, desc, sc, {"schedule": schedule, "allocation": allocation, "policy": policy,
                                                   "demand_multiplier": mult})

    slot_budget = plan["capacity"].gt(0).sum()
    slot_counts = alloc[list(IE2_COLUMN.values())]
    if (
        not slot_counts.ge(0).all().all()
        or not slot_counts.mod(1).eq(0).all().all()
        or slot_counts.sum().gt(slot_budget).any()
    ):
        raise ValueError("IE-2 slot counts must be whole, non-negative and within the machine's slot budget")
    physical_capacities = alloc["cap_phys"]
    if not physical_capacities.gt(0).all() or not physical_capacities.mod(1).eq(0).all():
        raise ValueError("IE-2 physical capacities must be positive whole units per slot")

    ie2_plans = {k: allocation_plan(plan, dict(zip(alloc["pid"], alloc[c]))) for k, c in IE2_COLUMN.items()}
    # The two Group E policies share the physical shelf that IE-2 used to compute s and S.
    policy_plan = allocation_plan(
        plan, dict(zip(alloc["pid"], alloc[IE2_COLUMN[3]])), dict(zip(alloc["pid"], physical_capacities.astype(int))),
    )
    targets = policy_plan.groupby("product_id")["par_level"].sum()
    policy = alloc.set_index("pid").reindex(targets.index)
    thresholds = policy["s_abc_MWF"]
    if (targets.ne(policy["S_MWF"]) | ~thresholds.between(0, targets) | thresholds.mod(1).ne(0)).any():
        raise ValueError("IE-2 reorder thresholds or targets do not match the physical slot allocation")
    s_points = thresholds.astype(int).to_dict()
    specs = []
    for sched, k in SHORT.items():
        specs.append(spec(f"A_visits_{k}", "A. Visit schedule", f"Current slot plan, {sched}", plan, sched))
    for k, plan_k in ie2_plans.items():
        sched = next(s for s, v in SHORT.items() if v == k)
        specs.append(spec(f"B_ie2_alloc_{k}", "B. IE-2 slot allocation",
                          f"IE-2 DP slot allocation for {sched}", plan_k, sched, allocation=f"IE-2 DP ({k}/wk)"))
    for m in DEMAND_LEVELS:
        specs.append(spec(f"C_demand_{m:.2f}", "C. Demand level", f"Demand x{m:.2f}, current plan, 5/wk",
                          plan, "5/wk Mon-Fri", m))
    for m in DROP_LEVELS:
        for sched, k in SHORT.items():
            if k == 6:
                continue
            specs.append(spec(f"D_drop_{m:.2f}_visits_{k}", "D. Demand drop",
                              f"Demand x{m:.2f} (observed drop), current plan, {sched}", plan, sched, m))
    for m in (1.0, 0.51):
        tag = "" if m == 1.0 else f"_demand_{m:.2f}"
        specs.append(spec(f"E_fill_to_par{tag}", "E. Replenishment rule",
                          f"Fill to par, IE-2 physical shelf (3/wk), demand x{m:.2f}", policy_plan,
                          "3/wk Mon-Wed-Fri", m, allocation="IE-2 DP, physical capacity (3/wk)"))
        specs.append(spec(f"E_sS{tag}", "E. Replenishment rule",
                          f"IE-2 (s, S) rule, IE-2 physical shelf (3/wk), demand x{m:.2f}", policy_plan,
                          "3/wk Mon-Wed-Fri", m, reorder=s_points, allocation="IE-2 DP, physical capacity (3/wk)",
                          policy="(s, S), paired thresholds and targets from IE-2"))
    return specs


def table(results: dict, ids: list[str], kpis=KEY_KPIS) -> pd.DataFrame:
    rows = []
    for sid in ids:
        k = results[sid]["kpis"]
        rows.append({"scenario_id": sid, **{c: k.loc[c, "mean"] for c in kpis}})
    return pd.DataFrame(rows).set_index("scenario_id")


def fig_schedules(results: dict, p_lo: float, p_hi: float, out: Path) -> None:
    ks = [6, 5, 3, 2, 1]
    x = np.arange(len(ks))
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8))
    series = [("A_visits_{}", "Current slot plan", SERIES[0]), ("B_ie2_alloc_{}", "IE-2 slot allocation", SERIES[1])]
    for j, (pat, label, color) in enumerate(series):
        ids = [pat.format(k) for k in ks]
        have = [i for i, sid in enumerate(ids) if sid in results]
        fr = [results[ids[i]]["kpis"].loc["fill_rate", "mean"] for i in have]
        lost = np.array([results[ids[i]]["kpis"].loc["lost_sales", "mean"] for i in have])
        lo = np.array([results[ids[i] + "_p_low"]["kpis"].loc["lost_sales", "mean"] for i in have])
        hi = np.array([results[ids[i] + "_p_high"]["kpis"].loc["lost_sales", "mean"] for i in have])
        off = (j - 0.5) * 0.36
        axes[0].bar(x[have] + off, fr, width=0.34, color=color, label=label)
        axes[1].bar(x[have] + off, lost, width=0.34, color=color, label=label)
        axes[1].errorbar(x[have] + off, lost, yerr=[lost - lo, hi - lost], fmt="none", ecolor=INK_2, elinewidth=1,
                         capsize=3)
    axes[0].set_ylim(0.5, 1.0)
    axes[0].set_yticks(np.arange(0.5, 1.001, 0.1))
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[0].set_title("Fill rate", fontsize=10.5)
    axes[1].set_title(f"Lost sales, units in 4 weeks (whiskers: p {p_lo:.2f}–{p_hi:.2f})", fontsize=10.5)
    for ax in axes:
        ax.set_xticks(x, [f"{k}/wk" for k in ks])
        ax.set_xlabel("Visits per week")
        ax.grid(axis="x", visible=False)
    axes[1].legend(loc="upper left", fontsize=8.5)
    fig.suptitle("Visit schedule and slot allocation (demand as in Jan–Aug 2008)", x=0.02, ha="left", fontsize=12,
                 fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_drop(results: dict, out: Path) -> None:
    ks = [5, 3, 2, 1]
    levels = [1.0] + DROP_LEVELS
    blues = ["#0d3b73", "#2a78d6", "#7fb0ea", "#bcd6f5"]  # one hue, dark = higher demand
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for m, color in zip(levels, blues):
        ids = [f"A_visits_{k}" if m == 1.0 else f"D_drop_{m:.2f}_visits_{k}" for k in ks]
        fr = [results[i]["kpis"].loc["fill_rate", "mean"] for i in ids]
        net = [results[i]["kpis"].loc["net_contribution", "mean"] for i in ids]
        label = "demand x1.00 (Jan–Aug 2008)" if m == 1.0 else f"demand x{m:.2f}"
        axes[0].plot(ks, fr, color=color, marker="o", markersize=5, label=label)
        axes[1].plot(ks, net, color=color, marker="o", markersize=5, label=label)
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    axes[0].set_title("Fill rate", fontsize=10.5)
    axes[1].set_title(f"Net contribution, 4 weeks (visit cost {VISIT_COST:.0f} assumed)", fontsize=10.5)
    axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for ax in axes:
        ax.set_xticks(ks)
        ax.set_xlabel("Visits per week")
        ax.invert_xaxis()
    axes[0].legend(loc="lower left", fontsize=8.5)
    fig.suptitle("Visit schedule under the observed demand drop (current slot plan)", x=0.02, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def _md(df: pd.DataFrame) -> str:
    return df.to_markdown(floatfmt=",.3f")


def main(replications: int = 1000, allocation_file: Path = IE2_ALLOC, out: Path | None = None) -> Path:
    t0 = time.time()
    out = out or MODULE_ROOT / "outputs" / "report5"
    out.mkdir(parents=True, exist_ok=True)
    _style()
    calibration_bytes = CALIBRATION.read_bytes()
    cal = json.loads(calibration_bytes)
    p, (p_lo, p_hi), sd = cal["walk_away_prob"], cal["walk_away_prob_range"], cal["weekend_sd"]
    p_lo, p_hi = round(p_lo, 2), round(p_hi, 2)

    ds = data.load_workbook()
    names = ds.products.set_index("product_id")["name"]
    plan = data.machine_configuration(ds, before=data.DEFAULT_WINDOW_END)
    dm, _ = fit_demand(ds, data.DEFAULT_WINDOW_START, data.DEFAULT_WINDOW_END, plan["product_id"].unique())
    dm = engine.DemandModel(dm.params, dm.weekend_factor, weekend_sd=sd)
    allocation_bytes = allocation_file.read_bytes()
    alloc = pd.read_csv(BytesIO(allocation_bytes))
    if not alloc["pid"].is_unique or set(alloc["pid"]) != set(plan["product_id"]):
        raise ValueError("IE-2 allocation and slot plan have different products")

    specs = build_specs(plan, alloc, p, replications)
    ranged = [s for s in specs if s.group[0] in "ABE"]
    specs += [with_p(s, p_lo, "_p_low") for s in ranged] + [with_p(s, p_hi, "_p_high") for s in ranged]
    results = run_catalog(specs, dm, progress=lambda i, n, sid: print(f"[{i}/{n}] {sid}", flush=True))

    metadata = {
        "title": "Machine 9561 what-if scenarios (CEN-2, Progress Report No. 5)",
        "status": "model-generated scenario results; read-only input for the LLM analyst",
        "data_source": "curated workbook Otomat_9561_Veri_Seti.xlsx (Conlon & Mortimer 2021 data), calibration "
                       "window 2008-01-01 to 2008-08-31",
        "input_provenance": {
            "workbook_sha256": sha256(data.DEFAULT_WORKBOOK.read_bytes()).hexdigest(),
            "calibration_sha256": sha256(calibration_bytes).hexdigest(),
            "ie2_allocation_sha256": sha256(allocation_bytes).hexdigest(),
            "ie2_allocation_file": allocation_file.name,
        },
        "demand_model": {"distribution": "Negative Binomial per product, censored MLE (Report No. 3)",
                         "weekend_factor": dm.weekend_factor, "weekend_sd": sd, "products": int(len(dm.params))},
        "walk_away_prob": {"value": p, "supported_range": [p_lo, p_hi], "kind": "derived (Report No. 4)"},
        "horizon_days": HORIZON, "replications": replications, "start": "Monday, machine full",
        "assumptions": [
            f"visit cost {VISIT_COST:.0f} per visit (assumed, same value as IE-2 Report No. 4)",
            "groups A-D use recorded August 2008 capacity; both Group E policies use the IE-2 physical shelf",
            "no seasonality and no holidays; demand drop modelled as a constant multiplier per scenario",
            "a delisted product keeps its customers; they substitute or walk away",
            "IE-2 slot allocations and reorder points are historical proposals, pending shared contract approval",
        ],
        "how_to_read": "scenario_catalog.csv describes each scenario; scenario_kpis.csv has one row per scenario "
                       "and KPI (mean and 95% confidence interval over replications); scenario_products.csv has "
                       "per-product means. Compare scenarios only within the same horizon. Report lost sales "
                       "together with the *_p_low / *_p_high variants.",
    }
    paths = export(results, out, metadata, names)

    # tables for the report
    tables = {
        "A_B": table(results, [f"A_visits_{k}" for k in (6, 5, 3, 2, 1)] + [f"B_ie2_alloc_{k}" for k in (5, 3, 2, 1)]),
        "C": table(results, ["A_visits_5"] + [f"C_demand_{m:.2f}" for m in DEMAND_LEVELS]),
        "D": table(results, [f"D_drop_{m:.2f}_visits_{k}" for m in DROP_LEVELS for k in (5, 3, 2, 1)]),
        "E": table(results, ["E_fill_to_par", "E_sS", "E_fill_to_par_demand_0.51", "E_sS_demand_0.51"]),
        "p_range": table(results, [s.scenario_id + suf for s in ranged for suf in ("_p_low", "")] +
                         [s.scenario_id + "_p_high" for s in ranged], ["fill_rate", "lost_sales", "net_contribution"]),
    }
    for k, t in tables.items():
        t.to_csv(out / f"table_{k}.csv")
    fig_schedules(results, p_lo, p_hi, out / "fig1_schedules.png")
    fig_drop(results, out / "fig2_demand_drop.png")
    alloc_view = alloc[["pid", "name", "abc", *IE2_COLUMN.values(), "s_abc_MWF"]].merge(
        plan.groupby("product_id").size().rename("current_slots"), left_on="pid", right_index=True)
    alloc_view.to_csv(out / "allocation_comparison.csv", index=False)

    text = [f"# Report No. 5 — what-if scenarios (generated)\n",
            f"p = {p} (range {p_lo}–{p_hi}), weekend_sd = {sd}, {HORIZON} days, {replications} replications, "
            f"{len(specs)} scenario runs in {time.time() - t0:.0f} s.\n"]
    for k, t in tables.items():
        text.append(f"\n## Table {k}\n\n{_md(t)}\n")
    text.append("\n## Result files for the LLM analyst\n\n" + "\n".join(f"- `{v.name}`" for v in paths.values()) + "\n")
    (out / "summary.md").write_text("".join(text), encoding="utf-8")
    print(f"done in {time.time() - t0:.0f} s -> {out}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--replications", type=int, default=1000)
    ap.add_argument("--ie2-allocation", type=Path, default=IE2_ALLOC)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    main(args.replications, args.ie2_allocation, args.output)
