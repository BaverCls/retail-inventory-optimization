"""What-if scenario building blocks and the result export for the LLM analyst.

- ``SCHEDULES``: visit schedules (weekdays with a night visit before them).
- ``allocation_plan``: a slot plan from a number of slots per product, for
  example IE-2's slot-allocation knapsack. A product with 0 slots stays in the
  demand model with capacity 0, so its customers substitute or walk away.
- ``run_catalog``: run a list of ``ScenarioSpec`` with common random numbers.
- ``export``: one catalog, one long KPI table, one product table and one JSON
  file with field descriptions and provenance, for the read-only LLM analyst.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from simulation import engine

# weekday numbers: 0 = Monday. Day 0 of every run is a Monday and starts full.
SCHEDULES: dict[str, tuple[int, ...]] = {
    "6/wk Mon-Sat (Friday-night visit)": (0, 1, 2, 3, 4, 5),
    "5/wk Mon-Fri": (0, 1, 2, 3, 4),
    "3/wk Mon-Wed-Fri": (0, 2, 4),
    "2/wk Mon-Thu": (0, 3),
    "1/wk Mon": (0,),
}

# Assumed visit cost per visit (same value as IE-2 Report No. 4, K = 10); not in the data.
VISIT_COST = 10.0

KPI_INFO = {
    "fill_rate": ("share", "units sold / first-choice demand (substitute purchases count as sold)"),
    "first_choice_fill_rate": ("share", "share of customers who bought the product they came for"),
    "customers": ("units", "first-choice demand in the horizon"),
    "units_sold": ("units", "first-choice plus substitute sales"),
    "substitute_sales": ("units", "sales to customers whose product was sold out"),
    "lost_sales": ("units", "customers who left without buying (depends strongly on p)"),
    "revenue": ("dataset currency", "units sold x observed unit price"),
    "gross_profit": ("dataset currency", "units sold x (unit price - unit cost)"),
    "net_contribution": ("dataset currency", "gross profit - VISIT_COST x visits (visit cost assumed)"),
    "visits": ("visits", "service visits in the horizon, including the Monday visit that fills the machine on day 0"),
    "product_refills": ("refills", "number of product restocks (a product refilled at a visit counts once)"),
    "units_restocked": ("units", "units put into the machine after day 0"),
    "stockout_product_days": ("product-days", "days on which a product could not serve all its customers"),
    "weekend_stockout_product_days": ("product-days", "stock-out product-days on Saturday or Sunday"),
    "avg_end_of_day_stock": ("units", "average units in the machine at the end of a day"),
}


@dataclass(frozen=True)
class ScenarioSpec:
    """One what-if scenario: an engine Scenario plus the labels the analyst sees."""

    scenario_id: str
    group: str
    description: str
    scenario: engine.Scenario
    labels: dict = field(default_factory=dict)  # schedule, allocation, policy, demand level, ...


def allocation_plan(base_plan: pd.DataFrame, slots: dict[int, int],
                    capacities: dict[int, int] | None = None) -> pd.DataFrame:
    """Slot plan with ``slots[product]`` slots per product.

    Each new slot gets the product's mean recorded slot capacity in ``base_plan``
    unless explicit per-product capacities are supplied (par = capacity).
    It retains the product's price and cost. A
    product with 0 slots gets one row with capacity 0 (delisted: no shelf space,
    customers still arrive).
    """
    per = base_plan.groupby("product_id").agg(
        capacity=("capacity", "mean"), unit_price=("unit_price", "mean"), unit_cost=("unit_cost", "mean"))
    missing = set(slots) - set(per.index)
    if missing:
        raise ValueError(f"products {sorted(missing)} are not in the base plan")
    rows = []
    for pid in sorted(slots):
        n = int(slots[pid])
        if n < 0:
            raise ValueError("number of slots must be >= 0")
        cap = int(round(per.loc[pid, "capacity"])) if capacities is None else capacities[pid]
        price, cost = per.loc[pid, "unit_price"], per.loc[pid, "unit_cost"]
        for k in range(max(n, 1)):
            c = cap if n > 0 else 0
            rows.append({"slot_id": f"P{pid}-{k + 1}", "product_id": int(pid), "capacity": c, "par_level": c,
                         "unit_price": price, "unit_cost": cost})
    return pd.DataFrame(rows)


def summarise_result(res: engine.ScenarioResult, visit_cost: float = VISIT_COST) -> pd.DataFrame:
    """KPI table (mean, CI) with visits counted from day 0 and the net contribution added."""
    s = res.summary.copy()
    visits = s.loc["restock_visits"].copy()
    visits[["mean", "ci_low", "ci_high"]] += 1  # the day-0 Monday visit that fills the machine
    s.loc["visits"] = visits
    net = s.loc["gross_profit"].copy()
    net[["mean", "ci_low", "ci_high"]] -= visit_cost * visits["mean"]
    s.loc["net_contribution"] = net
    return s.drop(index=["restock_visits", "lost_revenue_first_choice"], errors="ignore")


def run_catalog(specs: list[ScenarioSpec], demand: engine.DemandModel, progress=None) -> dict[str, dict]:
    """Run every scenario; returns {scenario_id: {"spec", "kpis", "products"}}."""
    out = {}
    for i, spec in enumerate(specs):
        res = engine.run_scenario(spec.scenario, demand)
        out[spec.scenario_id] = {"spec": spec, "kpis": summarise_result(res), "products": res.products}
        if progress:
            progress(i + 1, len(specs), spec.scenario_id)
    return out


def with_p(spec: ScenarioSpec, p: float, suffix: str) -> ScenarioSpec:
    """Same scenario with another walk-away probability (common random numbers kept)."""
    return replace(spec, scenario_id=f"{spec.scenario_id}{suffix}", group=f"{spec.group} (p range)",
                   scenario=replace(spec.scenario, walk_away_prob=p, name=f"{spec.scenario.name}{suffix}"),
                   labels={**spec.labels, "walk_away_prob": p})


def export(results: dict[str, dict], out: Path, metadata: dict, names: pd.Series) -> dict[str, Path]:
    """Write the analyst files: catalog, long KPI table, per-product table and one JSON bundle."""
    out.mkdir(parents=True, exist_ok=True)
    catalog, kpis, products = [], [], []
    for sid, r in results.items():
        spec, sc = r["spec"], r["spec"].scenario
        catalog.append({
            "scenario_id": sid, "group": spec.group, "description": spec.description,
            "visit_schedule": spec.labels.get("schedule"), "visits_per_week": len(sc.restock_weekdays),
            "slot_allocation": spec.labels.get("allocation"), "replenishment_policy": spec.labels.get("policy"),
            "demand_multiplier": sc.demand_multiplier, "walk_away_prob": sc.walk_away_prob,
            "horizon_days": sc.horizon_days, "replications": sc.replications, "seed": sc.seed,
            "slots_used": int((sc.slot_plan["capacity"] > 0).sum()),
            "products_on_shelf": int(sc.slot_plan.loc[sc.slot_plan["capacity"] > 0, "product_id"].nunique()),
            "shelf_units": int(np.minimum(sc.slot_plan["par_level"], sc.slot_plan["capacity"]).sum()),
        })
        for k, row in r["kpis"].iterrows():
            unit, meaning = KPI_INFO.get(k, ("", ""))
            kpis.append({"scenario_id": sid, "kpi": k, "mean": row["mean"], "ci_low": row["ci_low"],
                         "ci_high": row["ci_high"], "unit": unit})
        p = r["products"].copy()
        p.insert(0, "scenario_id", sid)
        p.insert(2, "name", p["product_id"].map(names))
        products.append(p)
    catalog = pd.DataFrame(catalog)
    kpis = pd.DataFrame(kpis)
    products = pd.concat(products, ignore_index=True)
    paths = {"catalog": out / "scenario_catalog.csv", "kpis": out / "scenario_kpis.csv",
             "products": out / "scenario_products.csv", "json": out / "scenario_results.json"}
    catalog.to_csv(paths["catalog"], index=False)
    kpis.to_csv(paths["kpis"], index=False)
    products.to_csv(paths["products"], index=False)
    bundle = {
        **metadata,
        "kpi_definitions": {k: {"unit": u, "meaning": m} for k, (u, m) in KPI_INFO.items()},
        "scenarios": catalog.to_dict(orient="records"),
        "kpis": kpis.to_dict(orient="records"),
    }
    paths["json"].write_text(json.dumps(bundle, indent=2, default=float, ensure_ascii=False), encoding="utf-8")
    return paths


__all__ = ["SCHEDULES", "VISIT_COST", "KPI_INFO", "ScenarioSpec", "allocation_plan", "run_catalog", "with_p",
           "export", "summarise_result"]
