import json

import numpy as np
import pandas as pd
import pytest

from simulation import engine, report5, scenarios

PLAN = pd.DataFrame({
    "slot_id": ["T1-C1", "T1-C2", "T1-C3"],
    "product_id": [1, 1, 2],
    "capacity": [10, 12, 8],
    "par_level": [10, 12, 8],
    "unit_price": [1.0, 1.0, 2.0],
    "unit_cost": [0.4, 0.4, 1.0],
})
DEMAND = engine.DemandModel(pd.DataFrame({"product_id": [1, 2], "mean_daily": [6.0, 3.0], "shape": [5.0, 5.0]}), 0.5)


def _run(plan, **kw):
    sc = engine.Scenario(plan, horizon_days=21, replications=50, walk_away_prob=0.5, **kw)
    return engine.run_scenario(sc, DEMAND)


def test_allocation_plan_uses_mean_slot_capacity_and_keeps_delisted_products():
    plan = scenarios.allocation_plan(PLAN, {1: 3, 2: 0})
    assert plan.loc[plan["product_id"] == 1, "capacity"].tolist() == [11, 11, 11]
    delisted = plan[plan["product_id"] == 2]
    assert len(delisted) == 1 and delisted["capacity"].item() == 0 and delisted["unit_price"].item() == 2.0


def test_delisted_product_customers_substitute_or_walk_away():
    res = _run(scenarios.allocation_plan(PLAN, {1: 3, 2: 0}))
    prod = res.products.set_index("product_id")
    assert prod.loc[2, "first_choice_sales"] == 0 and prod.loc[2, "slots"] == 0
    assert prod.loc[1, "substitute_sales"] > 0  # customers of product 2 buy product 1
    k = res.summary["mean"]
    assert k["units_sold"] + k["lost_sales"] == pytest.approx(k["customers"])


def test_reorder_points_refill_fewer_products_with_the_same_demand():
    base = _run(PLAN, restock_weekdays=(0, 2, 4))
    s_s = _run(PLAN, restock_weekdays=(0, 2, 4), reorder_points={1: 5, 2: 2})
    always = _run(PLAN, restock_weekdays=(0, 2, 4), reorder_points={1: 100, 2: 100})
    assert s_s.summary.loc["product_refills", "mean"] < base.summary.loc["product_refills", "mean"]
    assert s_s.summary.loc["customers", "mean"] == base.summary.loc["customers", "mean"]  # common random numbers
    assert always.summary.loc["units_sold", "mean"] == base.summary.loc["units_sold", "mean"]  # s >= S = fill to par


def test_missing_reorder_point_is_rejected():
    with pytest.raises(ValueError):
        _run(PLAN, reorder_points={1: 5})


def test_report5_replenishment_compares_policies_on_the_same_physical_shelf():
    alloc = pd.DataFrame({
        "pid": [1, 2], "cap_phys": [15, 16], "s_abc_MWF": [10, 11], "S_MWF": [30, 16],
        **{column: [2, 1] for column in report5.IE2_COLUMN.values()},
    })
    specs = {spec.scenario_id: spec.scenario for spec in report5.build_specs(PLAN, alloc, 0.7, 10)}
    pd.testing.assert_frame_equal(specs["E_fill_to_par"].slot_plan, specs["E_sS"].slot_plan)
    assert specs["E_sS"].slot_plan["capacity"].tolist() == [15, 15, 16]
    assert specs["E_sS"].reorder_points == {1: 10, 2: 11}
    alloc.loc[1, "s_abc_MWF"] = 17
    with pytest.raises(ValueError, match="reorder thresholds"):
        report5.build_specs(PLAN, alloc, 0.7, 10)
    alloc.loc[1, report5.IE2_COLUMN[3]] = 2
    with pytest.raises(ValueError, match="slot budget"):
        report5.build_specs(PLAN, alloc, 0.7, 10)


def test_export_writes_catalog_kpis_and_json(tmp_path):
    sc = engine.Scenario(PLAN, name="x", horizon_days=14, replications=20)
    spec = scenarios.ScenarioSpec("x", "A. test", "test scenario", sc, {"schedule": "5/wk Mon-Fri"})
    results = scenarios.run_catalog([spec], DEMAND)
    k = results["x"]["kpis"]
    assert k.loc["visits", "mean"] == k.loc["visits", "ci_low"] == 10  # 9 restock visits + the day-0 fill
    assert k.loc["net_contribution", "mean"] == pytest.approx(k.loc["gross_profit", "mean"] - 10 * scenarios.VISIT_COST)
    paths = scenarios.export(results, tmp_path, {"title": "t"}, pd.Series({1: "a", 2: "b"}))
    bundle = json.loads(paths["json"].read_text(encoding="utf-8"))
    assert bundle["scenarios"][0]["scenario_id"] == "x" and "fill_rate" in bundle["kpi_definitions"]
    kpis = pd.read_csv(paths["kpis"])
    assert {"scenario_id", "kpi", "mean", "ci_low", "ci_high", "unit"} <= set(kpis.columns)
    assert np.isfinite(kpis["mean"]).all()
