"""Produce the tables, figures and baseline runs for Progress Report No. 3.

Run from modules/scenario-engine:  python -m simulation.report3
Outputs go to outputs/report3/.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

from simulation import data, demand, engine  # noqa: E402

MODULE_ROOT = Path(__file__).resolve().parents[1]
WALK_AWAY_ASSUMED = 0.5  # assumption until calibrated in Report No. 4

# Reference categorical palette (light mode) and ink colours
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]
INK, INK_2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def _style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
            "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "axes.titlecolor": INK,
            "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
            "xtick.color": INK_2, "ytick.color": INK_2, "axes.grid": True, "grid.color": GRID,
            "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
            "legend.frameon": False, "font.size": 9.5, "lines.linewidth": 2,
        }
    )


def fig_demand_correction(est: pd.DataFrame, out: Path) -> None:
    d = est.sort_values("mean_daily")
    y = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(6.6, 5.3))
    ax.hlines(y, d["naive_rate"], d["mean_daily"], color=GRID, linewidth=2, zorder=1)
    ax.scatter(d["naive_rate"], y, s=42, color=SERIES[0], label="Sales-based (ignores stock-outs)", zorder=2,
               edgecolor="white", linewidth=1.5)
    ax.scatter(d["mean_daily"], y, s=42, color=SERIES[1], label="Censoring-corrected NB estimate", zorder=3,
               edgecolor="white", linewidth=1.5)
    for yi, (_, r) in zip(y, d.iterrows()):
        uplift = r["uplift_vs_sales"]
        if uplift >= 0.05:
            ax.annotate(f"+{uplift:.0%}", (r["mean_daily"], yi), xytext=(6, 0), textcoords="offset points",
                        va="center", color=INK_2, fontsize=8.5)
    ax.set_yticks(y, d["name"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Mean demand per weekday (units)")
    fig.suptitle("Stock-outs hide demand: estimated daily demand per product", x=0.02, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_distribution_fit(pi: pd.DataFrame, est: pd.DataFrame, product_id: int, name: str, out: Path) -> None:
    g = pi[(pi["product_id"] == product_id) & ~pi["censored"] & (pi["weekend_days"] == 0)
           & (pi["weekday_days"] == 1)]
    x = g["units_sold"].to_numpy()
    e = g["weekday_days"].to_numpy()
    row = est.set_index("product_id").loc[product_id]
    k = np.arange(0, max(x.max(), int(row["mean_daily"] * 3)) + 1)
    p_nb = row["shape"] / (row["shape"] + row["mean_daily"])
    nb = np.mean([stats.nbinom.pmf(k, row["shape"] * ei, p_nb) for ei in e], axis=0)
    po = np.mean([stats.poisson.pmf(k, row["poisson_rate"] * ei) for ei in e], axis=0)
    freq = np.bincount(x, minlength=len(k))[: len(k)] / len(x)

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar(k, freq, width=0.9, color="#c9c8c2", edgecolor="white", linewidth=1.5, label=f"Observed ({len(x)} one-day intervals)")
    ax.plot(k, nb, color=SERIES[1], marker="o", markersize=5, label="Negative Binomial fit")
    ax.plot(k, po, color=SERIES[0], marker="o", markersize=5, label="Poisson fit")
    ax.set_xlabel("Units sold in a one-weekday interval")
    ax.set_ylabel("Share of intervals")
    ax.set_title(f"{name}: demand is more variable than Poisson")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_stock_trace(trace: pd.DataFrame, names: dict, shelf: dict, product_ids: list[int], out: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    days = np.sort(trace["day"].unique())
    weekend = trace.drop_duplicates("day").set_index("day")["weekday"].isin(["Sat", "Sun"])
    for dday in days[weekend.loc[days].to_numpy()]:
        ax.axvspan(dday - 0.5, dday + 0.5, color="#f3f2ef", zorder=0, linewidth=0)
    for color, pid in zip(SERIES, product_ids):
        t = trace[trace["product_id"] == pid].sort_values("day")
        ax.step(t["day"], t["end_stock"], where="mid", color=color, label=f"{names[pid]} (shelf {shelf[pid]})")
        empty = t[t["end_stock"] == 0]
        ax.scatter(empty["day"], empty["end_stock"], s=40, color=color, edgecolor="white", linewidth=1.5, zorder=3)
    ax.set_xlim(-0.5, days.max() + 0.5)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Day (shaded = weekend, no service visit)")
    ax.set_ylabel("End-of-day stock (units)")
    ax.set_title("Simulated stock, baseline plan, one replication")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def main(replications: int = 1000) -> Path:
    out = MODULE_ROOT / "outputs" / "report3"
    out.mkdir(parents=True, exist_ok=True)
    _style()

    ds = data.load_workbook()
    plan = data.machine_configuration(ds, before=data.DEFAULT_WINDOW_END)
    current = plan["product_id"].unique()
    pi = data.product_intervals(ds)
    pi_cur = pi[pi["product_id"].isin(current)]

    est, w = demand.estimate_demand(pi, current)
    est = est.merge(ds.products, on="product_id")
    est.to_csv(out / "demand_parameters.csv", index=False)
    plan.merge(ds.products, on="product_id").to_csv(out / "baseline_slot_plan.csv", index=False)

    dm = engine.DemandModel(est[["product_id", "mean_daily", "shape"]], w)
    results = {}
    for horizon in (30, 90):
        sc = engine.Scenario(plan, name=f"baseline_{horizon}d", horizon_days=horizon, replications=replications,
                             walk_away_prob=WALK_AWAY_ASSUMED, keep_trace=(horizon == 30))
        results[horizon] = engine.run_scenario(sc, dm)
        results[horizon].save(out)

    names = est.set_index("product_id")["name"].to_dict()
    shelf = plan.groupby("product_id").apply(
        lambda g: int(np.minimum(g["par_level"], g["capacity"]).sum()), include_groups=False).to_dict()
    top3 = est.nlargest(3, "mean_daily")["product_id"].tolist()
    fig_demand_correction(est, out / "fig1_demand_correction.png")
    best_fit = est.loc[est["n_weekday_censored"] == 0].nlargest(1, "mean_daily").iloc[0]
    fig_distribution_fit(pi_cur, est, int(best_fit["product_id"]), best_fit["name"], out / "fig2_distribution_fit.png")
    fig_stock_trace(results[30].trace, names, shelf, top3, out / "fig3_stock_trace.png")

    weekly_obs = data.observed_weekly_units(ds, product_ids=current)
    r30 = results[30].summary["mean"]
    sim_weekly = r30["units_sold"] / 30 * 7
    _write_summary(out, ds, pi_cur, est, w, plan, results, weekly_obs, sim_weekly)
    return out


def _write_summary(out, ds, pi_cur, est, w, plan, results, weekly_obs, sim_weekly) -> None:
    def kpi_table(res):
        s = res.summary
        lines = ["| KPI | Mean | 95% CI |", "| --- | ---: | --- |"]
        for k in ["customers", "units_sold", "substitute_sales", "lost_sales", "fill_rate", "first_choice_fill_rate",
                  "revenue", "gross_profit", "stockout_product_days", "weekend_stockout_product_days", "restock_visits",
                  "avg_end_of_day_stock"]:
            m, lo, hi = s.loc[k, ["mean", "ci_low", "ci_high"]]
            fmt = "{:.3f}" if "rate" in k else "{:,.1f}"
            lines.append(f"| {k} | {fmt.format(m)} | {fmt.format(lo)} – {fmt.format(hi)} |")
        return "\n".join(lines)

    top = est.nlargest(5, "uplift_vs_sales")[["name", "naive_rate", "mean_daily", "uplift_vs_sales", "n_weekday_censored"]]
    nb_pref = int((est["preferred"] == "NegBin").sum())
    text = f"""# Report No. 3 — simulation results summary (generated)

## Data preparation
- Calibration window: {data.DEFAULT_WINDOW_START.date()} to {data.DEFAULT_WINDOW_END.date()} (stable assortment and sales level; sales fall by about half from September 2008).
- Machine configuration at the end of the window: {len(plan)} slots, {plan['product_id'].nunique()} products, {int(plan['capacity'].sum())} units capacity.
- Product-interval observations: {len(pi_cur):,}; censored (all slots of the product empty on arrival): {int(pi_cur['censored'].sum())} ({pi_cur['censored'].mean():.1%}).

## Demand model
- Weekday demand fitted on intervals without weekend days; weekend factor (shared, ML on weekend intervals): **{w:.3f}** (a weekend day has about {w:.0%} of weekday demand).
- Negative Binomial preferred over Poisson by AIC for **{nb_pref} of {len(est)}** products; median dispersion index {est['dispersion_index'].median():.2f} (Poisson = 1).
- Total mean demand: {est['mean_daily'].sum():.1f} units per weekday (sales-based estimate {est['naive_rate'].sum():.1f}, +{est['mean_daily'].sum() / est['naive_rate'].sum() - 1:.1%}).
- Largest stock-out corrections:

{top.to_markdown(index=False, floatfmt='.3f')}

## Baseline simulation (fill to par, service Mon–Fri, walk-away probability p = {WALK_AWAY_ASSUMED} assumed)
### 30 days, {results[30].summary.loc['restock_visits', 'mean']:.0f} service visits
{kpi_table(results[30])}

### 90 days
{kpi_table(results[90])}

## First plausibility check (full validation in Report No. 4)
- Observed weekly units of these products in the window: mean {weekly_obs.mean():.1f}, median {weekly_obs.median():.1f} (IQR {weekly_obs.quantile(.25):.0f}–{weekly_obs.quantile(.75):.0f}, {len(weekly_obs)} weeks).
- Simulated weekly units sold (30-day baseline): {sim_weekly:.1f}.
"""
    (out / "summary.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replications", type=int, default=1000)
    print(f"outputs written to {main(parser.parse_args().replications)}")
