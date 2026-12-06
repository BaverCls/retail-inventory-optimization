"""Validation and walk-away calibration for Progress Report No. 4.

Run from modules/scenario-engine:  python -m simulation.report4
Outputs go to outputs/report4/ (``summary.md`` lists the key numbers).

1. Calibrate the walk-away probability ``p`` by replaying the calibration
   window on the real visit calendar (method of simulated moments, two moments).
2. Validate weekly machine sales: in-sample, a temporal out-of-sample split and
   the Sep 2008 - Feb 2009 hold-out (sales level drop).
3. Check product stock-out frequency against the data.
4. Sensitivity of the Report No. 3 baseline KPIs to ``p``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pandas.tseries.holiday import USFederalHolidayCalendar  # noqa: E402

from simulation import data, demand, engine, replay  # noqa: E402
from simulation.report3 import GRID, INK, INK_2, SERIES, _style  # noqa: E402

MODULE_ROOT = Path(__file__).resolve().parents[1]
CAL_START, CAL_END = data.DEFAULT_WINDOW_START, data.DEFAULT_WINDOW_END
SPLIT = pd.Timestamp("2008-07-01")  # temporal out-of-sample: fit Jan-Jun, test Jul-Aug
HOLDOUT_END = pd.Timestamp("2009-03-01")  # last visit in the data: 2009-02-20
P_GRID = np.round(np.linspace(0, 1, 21), 2)
SENS_GRID = np.round(np.linspace(0, 1, 11), 1)
SENS_KPIS = ["fill_rate", "first_choice_fill_rate", "units_sold", "substitute_sales", "lost_sales", "revenue",
             "gross_profit"]


# --------------------------------------------------------------------------- helpers
def fit_demand(ds: data.Dataset, start: pd.Timestamp, end: pd.Timestamp, product_ids=None):
    est, w = demand.estimate_demand(data.product_intervals(ds, start, end), product_ids)
    return engine.DemandModel(est[["product_id", "mean_daily", "shape"]], w), est


def interval_exposure(inp: replay.ReplayInput, weekend_factor: float) -> np.ndarray:
    """Weekday-equivalent demand days of each compared interval."""
    d = inp.events["service_date"]
    days = [data.count_days(a, b) for a, b in zip(d.iloc[:-1], d.iloc[1:])]
    return np.array([wd + weekend_factor * we for wd, we in days])


def observed_arrays(inp: replay.ReplayInput, res: replay.ReplayResult) -> tuple[np.ndarray, np.ndarray]:
    """Observed units sold and empty-on-arrival as (events, products) arrays aligned with ``res``."""
    idx = pd.MultiIndex.from_product([res.events["event_id"], res.product_ids], names=["event_id", "product_id"])
    o = inp.observed.set_index(["event_id", "product_id"]).reindex(idx)
    shape = (len(res.events), len(res.product_ids))
    sold = o["units_sold"].fillna(0).to_numpy().reshape(shape)
    empty = o["empty_on_arrival"].fillna(False).astype(bool).to_numpy().reshape(shape)
    return sold, empty


def substitution_excess(sold, empty, on_shelf, expected) -> np.ndarray:
    """Sales of in-stock products relative to model demand, in intervals with vs without a stock-out.

    ``sold``/``empty`` are (..., events, products); returns one value per leading index.
    A positive value means in-stock products sell more when something else sold out.
    """
    instock = on_shelf & ~empty
    any_out = (empty & on_shelf).any(axis=-1, keepdims=True)
    def ratio(mask):
        return (sold * mask).sum(axis=(-2, -1)) / (expected * mask).sum(axis=(-2, -1))
    return ratio(instock & any_out) / ratio(instock & ~any_out) - 1


def holiday_intervals(inp: replay.ReplayInput) -> np.ndarray:
    """True for compared intervals that contain a US federal holiday.

    The model treats a holiday as an ordinary weekday; the source machine is in a
    US office, where demand on those days is far lower.
    """
    d = inp.events["service_date"]
    hol = USFederalHolidayCalendar().holidays(d.min(), d.max())
    return np.array([bool(((hol >= a) & (hol < b)).any()) for a, b in zip(d.iloc[:-1], d.iloc[1:])])


def weekly_table(inp: replay.ReplayInput, res: replay.ReplayResult) -> pd.DataFrame:
    """Observed vs simulated machine units per week (Monday weeks of the service date).

    The first and last weeks are dropped because they are partial. ``sim_self_ape``
    is the error a single simulated path makes against the simulated mean: the
    MAPE to expect if the model were exactly right.
    """
    week = res.events["service_date"].dt.to_period("W-SUN").dt.start_time.to_numpy()
    weeks = np.unique(week)
    member = (week[:, None] == weeks[None, :]).astype(float)
    obs = replay.observed_event_totals(inp).to_numpy() @ member
    sim = res.event_totals() @ member
    mean = sim.mean(axis=0)
    t = pd.DataFrame({"week": weeks, "observed": obs, "sim_mean": mean,
                      "sim_p05": np.percentile(sim, 5, axis=0), "sim_p95": np.percentile(sim, 95, axis=0),
                      "sim_self_ape": (np.abs(sim - mean) / np.maximum(sim, 1)).mean(axis=0),
                      "holiday": holiday_intervals(inp).astype(float) @ member > 0})
    return t.iloc[1:-1].reset_index(drop=True)


def fit_stats(t: pd.DataFrame) -> dict:
    ape = (t["sim_mean"] - t["observed"]).abs() / t["observed"]
    inside = (t["observed"] >= t["sim_p05"]) & (t["observed"] <= t["sim_p95"])
    return {"weeks": len(t), "mape": ape.mean(), "median_ape": ape.median(),
            "bias": t["sim_mean"].sum() / t["observed"].sum() - 1, "coverage_90": inside.mean(),
            "model_noise_mape": t["sim_self_ape"].mean(), "obs_weekly_cv": t["observed"].std() / t["observed"].mean(),
            "sim_weekly_cv": (t["sim_p95"] - t["sim_p05"]).mean() / 3.29 / t["sim_mean"].mean()}


def solve_p(grid: np.ndarray, sim_mean: np.ndarray, sim_sd: np.ndarray, observed: float) -> dict:
    """p where the simulated moment equals the data, plus the range consistent with it at 95%.

    The moments fall as p rises, so the crossing is found by linear interpolation.
    The range keeps grid values where |observed - mean| <= 1.96 sd (sd across
    replications = sampling variability of one historical path).
    """
    diff = sim_mean - observed
    est = np.nan
    for k in range(len(grid) - 1):
        if diff[k] == 0:
            est = grid[k]
            break
        if diff[k] * diff[k + 1] < 0:
            est = grid[k] + (grid[k + 1] - grid[k]) * diff[k] / (diff[k] - diff[k + 1])
            break
    ok = grid[np.abs(diff) <= 1.96 * sim_sd]
    return {"p_hat": est, "p_low": ok.min() if len(ok) else np.nan, "p_high": ok.max() if len(ok) else np.nan}


# --------------------------------------------------------------------------- figures
def fig_weekly(tables: dict[str, pd.DataFrame], adjusted: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.4))
    full = pd.concat([tables["in_sample"], tables["holdout"]], ignore_index=True)
    ax.fill_between(full["week"], full["sim_p05"], full["sim_p95"], color=SERIES[1], alpha=0.15, linewidth=0,
                    label="Simulated 90% range")
    ax.plot(full["week"], full["sim_mean"], color=SERIES[1], label="Simulated mean (calibration-window demand)")
    ax.plot(adjusted["week"], adjusted["sim_mean"], color=SERIES[2], linestyle="--",
            label="Hold-out, demand level re-estimated")
    ax.plot(full["week"], full["observed"], color=SERIES[0], marker="o", markersize=3.5, label="Observed")
    ax.axvline(CAL_END, color=INK_2, linewidth=1, linestyle=":")
    ax.annotate("hold-out →", (CAL_END, ax.get_ylim()[1] * 0.97), xytext=(6, 0), textcoords="offset points",
                color=INK_2, fontsize=8.5, va="top")
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Machine units sold per week")
    ax.set_title("Historical replay: weekly sales, observed vs simulated")
    ax.legend(loc="lower left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_calibration(cal: pd.DataFrame, obs: dict, sol: dict, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    panels = [("total", "Units sold in the window", "{:,.0f}"), ("excess", "Excess sales of in-stock products", "{:.1%}")]
    for ax, (m, label, fmt) in zip(axes, panels):
        lo, hi = cal[f"{m}_mean"] - 1.96 * cal[f"{m}_sd"], cal[f"{m}_mean"] + 1.96 * cal[f"{m}_sd"]
        ax.fill_between(cal["p"], lo, hi, color=SERIES[1], alpha=0.15, linewidth=0)
        ax.plot(cal["p"], cal[f"{m}_mean"], color=SERIES[1], label="Simulated (mean, 95% range)")
        ax.axhline(obs[m], color=SERIES[0], label="Observed")
        p_hat = sol[m]["p_hat"]
        if np.isfinite(p_hat):
            ax.axvline(p_hat, color=INK_2, linestyle=":", linewidth=1)
            ax.annotate(f"p = {p_hat:.2f}", (p_hat, obs[m]), xytext=(5, 8), textcoords="offset points",
                        color=INK, fontsize=8.5)
        ax.set_xlabel("Walk-away probability p")
        ax.set_title(label, fontsize=10.5)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _, f=fmt: f.format(v)))
    axes[0].legend(loc="upper right", fontsize=8.5)
    fig.suptitle("Calibrating p on the historical replay (Jan–Aug 2008)", x=0.02, ha="left", fontsize=12,
                 fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_sensitivity(sens: pd.DataFrame, bracket: tuple[float, float], out: Path) -> None:
    panels = [("fill_rate", "Fill rate", "{:.1%}"), ("lost_sales", "Lost sales (units / 30 days)", "{:,.0f}"),
              ("gross_profit", "Gross profit (30 days)", "{:,.0f}")]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
    for ax, (k, title, fmt) in zip(axes, panels):
        ax.axvspan(*bracket, color="#f3f2ef", linewidth=0, zorder=0)
        ax.fill_between(sens["p"], sens[f"{k}_ci_low"], sens[f"{k}_ci_high"], color=SERIES[0], alpha=0.2, linewidth=0)
        ax.plot(sens["p"], sens[f"{k}_mean"], color=SERIES[0], marker="o", markersize=4)
        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel("Walk-away probability p")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _, f=fmt: f.format(v)))
    fig.suptitle("Baseline plan KPIs vs p (shaded: range supported by the data)", x=0.02, ha="left", fontsize=12,
                 fontweight="bold", color=INK)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fig_stockouts(prod: pd.DataFrame, out: Path) -> None:
    d = prod[prod["intervals"] >= 50]
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    top = max(d["obs_empty_rate"].max(), d["sim_empty_rate"].max()) * 1.08
    ax.plot([0, top], [0, top], color=GRID, linewidth=1.5, zorder=1)
    ax.scatter(d["obs_empty_rate"], d["sim_empty_rate"], s=42, color=SERIES[0], edgecolor="white", linewidth=1.5,
               zorder=2)
    gap = (d["sim_empty_rate"] - d["obs_empty_rate"]).abs()
    for _, r in d[(d["obs_empty_rate"] >= 0.15) | (gap >= 0.05)].iterrows():  # busy or clearly off the line
        ax.annotate(r["name"], (r["obs_empty_rate"], r["sim_empty_rate"]), xytext=(5, -3), textcoords="offset points",
                    fontsize=8, color=INK_2)
    ax.set_xlim(0, top)
    ax.set_ylim(0, top)
    ax.set_xlabel("Observed share of intervals sold out")
    ax.set_ylabel("Simulated share of intervals sold out")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_title("Stock-out frequency per product (on the line = match)", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main(replications: int = 200, sens_replications: int = 1000) -> Path:
    out = MODULE_ROOT / "outputs" / "report4"
    out.mkdir(parents=True, exist_ok=True)
    _style()
    ds = data.load_workbook()
    names = ds.products.set_index("product_id")["name"]

    # demand model on the calibration window, all products that were on the shelf
    dm, est = fit_demand(ds, CAL_START, CAL_END)
    inp = replay.build_replay_input(ds, CAL_START, CAL_END)
    expected = None

    # 1. calibration of p ------------------------------------------------------
    rows, weekly_by_p = [], {}
    obs_m = {}
    for p in P_GRID:
        res = replay.simulate_replay(inp, dm, float(p), replications)
        if expected is None:
            mu = est.set_index("product_id").loc[res.product_ids, "mean_daily"].to_numpy()
            expected = interval_exposure(inp, dm.weekend_factor)[:, None] * mu[None, :]
            o_sold, o_empty = observed_arrays(inp, res)
            obs_m = {"total": float(o_sold.sum()),
                     "excess": float(substitution_excess(o_sold, o_empty, res.on_shelf, expected))}
        tot = res.event_totals().sum(axis=1)
        exc = substitution_excess(res.sold, res.empty, res.on_shelf[None], expected[None])
        wk = weekly_table(inp, res)
        weekly_by_p[float(p)] = wk
        st = fit_stats(wk)
        rows.append({"p": p, "total_mean": tot.mean(), "total_sd": tot.std(ddof=1), "excess_mean": exc.mean(),
                     "excess_sd": exc.std(ddof=1), "weekly_mape": st["mape"], "weekly_bias": st["bias"],
                     "coverage_90": st["coverage_90"], "lost_share": res.lost.sum() / (res.sold.sum() + res.lost.sum())})
    cal = pd.DataFrame(rows)
    sol = {m: solve_p(P_GRID, cal[f"{m}_mean"].to_numpy(), cal[f"{m}_sd"].to_numpy(), obs_m[m])
           for m in ("total", "excess")}
    z = sum(((obs_m[m] - cal[f"{m}_mean"]) / cal[f"{m}_sd"]) ** 2 for m in ("total", "excess"))
    cal["smm_objective"] = z
    p_smm = float(cal.loc[z.idxmin(), "p"])
    bracket = tuple(sorted((sol["total"]["p_hat"], sol["excess"]["p_hat"])))
    cal.to_csv(out / "p_calibration.csv", index=False)
    fig_calibration(cal, obs_m, sol, out / "fig1_p_calibration.png")

    # 2. weekly validation at the calibrated p ---------------------------------
    tables = {"in_sample": weekly_by_p[p_smm]}
    dm_a, _ = fit_demand(ds, CAL_START, SPLIT)
    inp_b = replay.build_replay_input(ds, SPLIT, CAL_END)
    tables["out_of_sample"] = weekly_table(inp_b, replay.simulate_replay(inp_b, dm_a, p_smm, replications))
    inp_h = replay.build_replay_input(ds, CAL_END, HOLDOUT_END)
    res_h = replay.simulate_replay(inp_h, dm, p_smm, replications)
    tables["holdout"] = weekly_table(inp_h, res_h)
    level = tables["holdout"]["observed"].sum() / tables["holdout"]["sim_mean"].sum()
    adjusted = weekly_table(inp_h, replay.simulate_replay(inp_h, dm, p_smm, replications, demand_multiplier=level))
    tables["holdout_level_adjusted"] = adjusted
    metrics = pd.DataFrame(
        [{"period": k, "weeks_used": "all", **fit_stats(t)} for k, t in tables.items()]
        + [{"period": k, "weeks_used": "no holiday", **fit_stats(t[~t["holiday"]])} for k, t in tables.items()]
    )
    metrics.to_csv(out / "validation_metrics.csv", index=False)
    pd.concat([t.assign(period=k) for k, t in tables.items()]).to_csv(out / "weekly_validation.csv", index=False)
    hm = tables["holdout"].assign(month=lambda t: t["week"].dt.to_period("M").astype(str))
    monthly = hm.groupby("month")[["observed", "sim_mean"]].sum()
    monthly["observed_over_sim"] = monthly["observed"] / monthly["sim_mean"]
    monthly["service_events"] = inp_h.events.iloc[1:].groupby(
        inp_h.events["service_date"].iloc[1:].dt.to_period("M").astype(str)).size()
    monthly.to_csv(out / "holdout_monthly.csv")
    fig_weekly(tables, adjusted, out / "fig2_weekly_validation.png")

    # 3. stock-out frequency ---------------------------------------------------
    res = replay.simulate_replay(inp, dm, p_smm, replications)
    lt = res.long_table().merge(inp.observed, on=["event_id", "product_id"])
    prod = lt.groupby("product_id").agg(
        intervals=("event_id", "size"), obs_units=("units_sold", "sum"), sim_units=("sim_units_sold", "sum"),
        obs_empty_rate=("empty_on_arrival", "mean"), sim_empty_rate=("sim_empty_rate", "mean")).reset_index()
    prod.insert(1, "name", prod["product_id"].map(names))
    prod["units_error"] = prod["sim_units"] / prod["obs_units"] - 1
    prod = prod.sort_values("obs_units", ascending=False)
    prod.to_csv(out / "stockout_by_product.csv", index=False)
    # start-of-interval stock per product, from the shelf the previous event left
    ev = inp.events.reset_index().rename(columns={"index": "k"})
    start = inp.states.merge(ev, on="event_id").groupby(["k", "product_id"])["end_stock"].sum().reset_index()
    start["k"] += 1
    start = start.merge(ev[["k", "event_id"]], on="k").rename(columns={"end_stock": "start_stock"})
    busy = prod.head(5)["product_id"]
    bins = lt[lt["product_id"].isin(busy)].merge(start[["event_id", "product_id", "start_stock"]],
                                                 on=["event_id", "product_id"])
    bins["start_stock_bin"] = pd.cut(bins["start_stock"], [0, 6, 10, 14, 18, 24, 1000],
                                     labels=["1-6", "7-10", "11-14", "15-18", "19-24", "25+"])
    by_stock = bins.groupby("start_stock_bin", observed=True).agg(
        intervals=("event_id", "size"), obs_units=("units_sold", "mean"), sim_units=("sim_units_sold", "mean"),
        obs_empty_rate=("empty_on_arrival", "mean"), sim_empty_rate=("sim_empty_rate", "mean"))
    by_stock.to_csv(out / "stockout_by_start_stock.csv")
    fig_stockouts(prod, out / "fig3_stockout_check.png")

    # 4. sensitivity of the Report No. 3 baseline -------------------------------
    plan = data.machine_configuration(ds, before=CAL_END)
    dm3, _ = fit_demand(ds, CAL_START, CAL_END, plan["product_id"].unique())
    srows = []
    sens_grid = sorted({float(v) for v in SENS_GRID} | {p_smm} | {round(round(b / 0.05) * 0.05, 2) for b in bracket})
    for p in sens_grid:
        r = engine.run_scenario(engine.Scenario(plan, name=f"p_{p:.1f}", walk_away_prob=float(p), horizon_days=30,
                                                replications=sens_replications), dm3)
        row = {"p": p}
        for k in SENS_KPIS:
            row.update({f"{k}_mean": r.summary.loc[k, "mean"], f"{k}_ci_low": r.summary.loc[k, "ci_low"],
                        f"{k}_ci_high": r.summary.loc[k, "ci_high"]})
        srows.append(row)
    sens = pd.DataFrame(srows)
    sens.to_csv(out / "p_sensitivity.csv", index=False)
    fig_sensitivity(sens, bracket, out / "fig4_p_sensitivity.png")

    _write_summary(out, inp, est, dm, cal, obs_m, sol, p_smm, bracket, metrics, level, monthly, prod, by_stock, sens,
                   replications, sens_replications)
    return out


def _md(df: pd.DataFrame, **kw) -> str:
    return df.to_markdown(**kw)


def _write_summary(out, inp, est, dm, cal, obs_m, sol, p_smm, bracket, metrics, level, monthly, prod, by_stock, sens,
                   replications, sens_replications) -> None:
    pct = lambda v: f"{v:.1%}"  # noqa: E731
    labels = {"in_sample": "In-sample (Jan–Aug 2008)", "out_of_sample": "Out-of-sample (fit Jan–Jun, test Jul–Aug 2008)",
              "holdout": "Hold-out Sep 2008 – Feb 2009, calibration demand",
              "holdout_level_adjusted": f"Hold-out, demand level × {level:.2f}"}
    m = metrics.copy()
    mt = pd.DataFrame({
        "Period": m["period"].map(labels), "Weeks used": m["weeks_used"], "Weeks": m["weeks"].astype(int),
        "MAPE": m["mape"].map(pct), "MAPE if model exact": m["model_noise_mape"].map(pct),
        "Bias (sim/obs − 1)": m["bias"].map(pct), "Observed inside 90% range": m["coverage_90"].map(pct)})
    g = m.set_index(["period", "weeks_used"])
    ins, ins_nh = g.loc[("in_sample", "all")], g.loc[("in_sample", "no holiday")]
    oos = g.loc[("out_of_sample", "all")]

    ct = cal[cal["p"].isin(SENS_GRID)][["p", "total_mean", "excess_mean", "weekly_mape", "weekly_bias", "lost_share"]]
    ct = ct.assign(total_mean=ct["total_mean"].map("{:,.0f}".format), excess_mean=ct["excess_mean"].map(pct),
                   weekly_mape=ct["weekly_mape"].map(pct), weekly_bias=ct["weekly_bias"].map(pct),
                   lost_share=ct["lost_share"].map(pct))
    mape_range = (cal["weekly_mape"].min(), cal["weekly_mape"].max())

    b_lo, b_hi = (round(round(b / 0.05) * 0.05, 2) for b in bracket)
    sv = sens.set_index("p")
    st = sens[sens["p"].isin([0.0, b_lo, p_smm, b_hi, 1.0])]
    st = pd.DataFrame({"p": st["p"], "Fill rate": st["fill_rate_mean"].map(pct),
                       "Units sold": st["units_sold_mean"].map("{:,.0f}".format),
                       "Substitute sales": st["substitute_sales_mean"].map("{:,.1f}".format),
                       "Lost sales": st["lost_sales_mean"].map("{:,.1f}".format),
                       "Revenue": st["revenue_mean"].map("{:,.1f}".format),
                       "Gross profit": st["gross_profit_mean"].map("{:,.1f}".format)})
    fill_gap = sv.loc[b_lo, "fill_rate_mean"] - sv.loc[b_hi, "fill_rate_mean"]
    gp_gap = 1 - sv.loc[b_hi, "gross_profit_mean"] / sv.loc[b_lo, "gross_profit_mean"]
    lost_ratio = sv.loc[b_hi, "lost_sales_mean"] / sv.loc[b_lo, "lost_sales_mean"]

    ps = prod[prod["intervals"] >= 50].head(10)[["name", "obs_units", "sim_units", "units_error", "obs_empty_rate",
                                                 "sim_empty_rate"]]
    ps = ps.assign(sim_units=ps["sim_units"].round(0), units_error=ps["units_error"].map(pct),
                   obs_empty_rate=ps["obs_empty_rate"].map(pct), sim_empty_rate=ps["sim_empty_rate"].map(pct))
    bs = by_stock.assign(obs_empty_rate=by_stock["obs_empty_rate"].map(pct),
                         sim_empty_rate=by_stock["sim_empty_rate"].map(pct)).round(2)
    mo = monthly.assign(observed_over_sim=monthly["observed_over_sim"].round(2), sim_mean=monthly["sim_mean"].round(0))
    n_int = prod["intervals"].sum()
    obs_rate, sim_rate = prod["obs_empty_rate"] @ prod["intervals"] / n_int, prod["sim_empty_rate"] @ prod["intervals"] / n_int

    text = f"""# Report No. 4 — validation and calibration summary (generated)

Method: **historical replay**. Each service event restores every slot to the stock the
operator actually left (`end_stock` in the workbook); simulated demand then depletes it
until the next event. Sales per interval and sold-out flags are compared with the
workbook. {replications} replications per run; demand model from Report No. 3
(censored NB, weekend factor {dm.weekend_factor:.3f}), fitted on all {len(est)} products
that were on the shelf in the calibration window.

## 1. Walk-away probability p

The data has no direct measure of p. Two simulated moments respond to it:

- **Total units sold** in Jan–Aug 2008: observed {obs_m['total']:,.0f}. Lower p means
  more substitute purchases, so more simulated sales.
  → p = **{sol['total']['p_hat']:.2f}** (95% range {sol['total']['p_low']:.2f}–{sol['total']['p_high']:.2f}).
- **Excess sales of in-stock products** in intervals where another product sold out,
  relative to intervals without a stock-out: observed {pct(obs_m['excess'])}.
  → p = **{sol['excess']['p_hat']:.2f}** (95% range {sol['excess']['p_low']:.2f}–{sol['excess']['p_high']:.2f}).

The two estimates are biased in opposite directions. The demand estimates already
contain past substitute purchases, which pushes the first estimate up. Busy days raise
the sales of all products together and also cause stock-outs, which pushes the second
estimate down. The data therefore supports **p in [{bracket[0]:.2f}, {bracket[1]:.2f}]**.
The combined estimate (both moments, weighted by their simulation variance) is
**p = {p_smm:.2f}**; it replaces the assumed 0.5 in the validation below. Weekly MAPE
alone cannot pick p: it stays between {pct(mape_range[0])} and {pct(mape_range[1])} over the whole grid.

{_md(ct.rename(columns={'total_mean': 'Units sold (sim)', 'excess_mean': 'Excess (sim)', 'weekly_mape': 'Weekly MAPE',
                        'weekly_bias': 'Bias', 'lost_share': 'Lost share of demand'}), index=False)}

## 2. Weekly sales validation (p = {p_smm:.2f})

"MAPE if model exact" is the error one simulated path makes against the simulated mean,
i.e. the floor set by demand randomness. Holiday weeks contain a US federal holiday,
which the model treats as an ordinary weekday.

{_md(mt, index=False)}

- **Level:** in-sample bias is {pct(ins['bias'])}; the machine total is reproduced.
- **Variability:** observed weekly sales vary more than the model allows (coefficient of
  variation {ins['obs_weekly_cv']:.2f} observed vs {ins['sim_weekly_cv']:.2f} simulated), so only
  {pct(ins['coverage_90'])} of weeks fall inside the simulated 90% range ({pct(ins_nh['coverage_90'])} without
  holiday weeks). Days are independent in the model; real weeks share common shocks
  (holidays, absences, events). MAPE {pct(ins['mape'])} vs {pct(ins['model_noise_mape'])} if the model were exact.
- **Out-of-sample:** fitted on Jan–Jun and tested on Jul–Aug 2008 the model is {pct(oos['bias'])}
  too high: summer demand was lower than in the first half-year. The model has no seasonality.
- **Hold-out:** the visit calendar is real, so the fewer visits are already in the
  simulation; the remaining gap is the drop in demand itself, and it deepens month by month:

{_md(mo.rename(columns={'observed': 'Observed', 'sim_mean': 'Simulated', 'observed_over_sim': 'Obs / sim',
                        'service_events': 'Service events'}))}

  One overall demand multiplier (× {level:.2f}) removes the level bias but not the error
  (MAPE {pct(g.loc[('holdout_level_adjusted', 'all'), 'mape'])}), because the decline is gradual and
  the holiday weeks of Nov–Dec are almost empty. Scenarios for this period need a
  time-varying demand level, not one multiplier.

## 3. Stock-out frequency

Across all product intervals the simulation sells out in {pct(sim_rate)} of cases versus
{pct(obs_rate)} observed. Unit sales per product match closely, but the busiest products
sell out too often in the simulation:

{_md(ps.rename(columns={'name': 'Product', 'obs_units': 'Observed units', 'sim_units': 'Simulated units',
                        'units_error': 'Error', 'obs_empty_rate': 'Sold out (obs)', 'sim_empty_rate': 'Sold out (sim)'}),
     index=False)}

The gap depends on the stock left at the start of the interval (five busiest products):

{_md(bs.rename(columns={'intervals': 'Intervals', 'obs_units': 'Units sold (obs)', 'sim_units': 'Units sold (sim)',
                        'obs_empty_rate': 'Sold out (obs)', 'sim_empty_rate': 'Sold out (sim)'}))}

With a mid-sized starting stock the simulation sells out much more often than the
machine did, while with a large stock real sales are higher than simulated. Two
explanations fit: stock-dependent demand (a fuller column sells more) or recording
noise in the stock counts (sales are derived as previous end stock minus arrival
stock). The demand model assumes neither, so it overstates stock-outs and therefore
lost demand. This also widens the p bracket above.

## 4. Sensitivity of the baseline plan to p (30 days, {sens_replications} replications)

{_md(st, index=False)}

Across the supported range (p {b_lo:.2f}–{b_hi:.2f}) the fill rate changes by
{fill_gap * 100:.1f} percentage points and gross profit by {pct(gp_gap)}. Lost sales change by a factor
of {lost_ratio:.1f}, so lost-sales results must be reported with the p range.

## Figures
- `fig1_p_calibration.png` — both moments vs p with the observed values
- `fig2_weekly_validation.png` — weekly observed vs simulated, Jan 2008 – Feb 2009
- `fig3_stockout_check.png` — sold-out share per product, observed vs simulated
- `fig4_p_sensitivity.png` — baseline KPIs vs p
"""
    (out / "summary.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replications", type=int, default=200, help="replications per historical replay")
    parser.add_argument("--sens-replications", type=int, default=1000, help="replications per sensitivity run")
    args = parser.parse_args()
    print(f"outputs written to {main(args.replications, args.sens_replications)}")
