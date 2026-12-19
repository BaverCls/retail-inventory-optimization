import numpy as np
import pandas as pd
import pytest

from simulation import demand, engine
from simulation.data import count_days, service_dates


def test_friday_to_monday_interval_has_one_weekday_and_two_weekend_days():
    assert count_days(pd.Timestamp("2008-01-04"), pd.Timestamp("2008-01-07")) == (1, 2)


def test_night_visits_serve_the_next_business_day():
    visits = pd.Series(pd.to_datetime(["2008-01-07 23:10", "2008-01-08 02:30", "2008-01-08 07:45"]))
    assert (service_dates(visits) == pd.Timestamp("2008-01-08")).all()


def _synthetic_intervals(lam, shape, w, n=3000, cap=None, seed=0):
    rng = np.random.default_rng(seed)
    weekday = rng.choice([1.0, 1.0, 1.0, 2.0, 1.0], size=n)
    weekend = rng.choice([0.0, 0.0, 0.0, 0.0, 2.0], size=n)
    e = weekday + w * weekend
    x = rng.negative_binomial(shape * e, shape / (shape + lam))
    censored = np.zeros(n, dtype=bool)
    if cap is not None:
        censored = x >= cap
        x = np.minimum(x, cap)
    return pd.DataFrame(
        {"visit_id": np.arange(n), "product_id": 1, "units_sold": x, "censored": censored,
         "weekday_days": weekday, "weekend_days": weekend}
    )


def test_negative_binomial_fit_recovers_parameters():
    df = _synthetic_intervals(lam=5.0, shape=2.0, w=1.0)
    fit = demand.fit_negative_binomial(df["units_sold"], df["weekday_days"] + df["weekend_days"], df["censored"])
    assert fit.mean_daily == pytest.approx(5.0, rel=0.05)
    assert fit.shape == pytest.approx(2.0, rel=0.2)


def test_censored_fit_corrects_stockout_bias():
    df = _synthetic_intervals(lam=6.0, shape=3.0, w=1.0, cap=8)
    e = df["weekday_days"] + df["weekend_days"]
    fit = demand.fit_negative_binomial(df["units_sold"], e, df["censored"])
    naive = df["units_sold"].sum() / e.sum()
    assert naive < 5.5  # censoring hides demand
    assert fit.mean_daily == pytest.approx(6.0, rel=0.07)


def test_weekend_factor_is_recovered():
    df = _synthetic_intervals(lam=8.0, shape=4.0, w=0.4, n=4000)
    table, w = demand.estimate_demand(df)
    assert w == pytest.approx(0.4, abs=0.06)
    assert table.loc[0, "mean_daily"] == pytest.approx(8.0, rel=0.06)


def _machine(capacity=10, products=(1, 2, 3)):
    plan = pd.DataFrame(
        {"slot_id": [f"T1-C{i}" for i in range(len(products))], "product_id": list(products),
         "capacity": capacity, "par_level": capacity, "unit_price": 1.0, "unit_cost": 0.4}
    )
    params = pd.DataFrame({"product_id": list(products), "mean_daily": [6.0, 3.0, 1.0], "shape": [2.0, 2.0, 2.0]})
    return plan, engine.DemandModel(params, weekend_factor=0.5)


def test_every_customer_is_served_or_lost():
    plan, dm = _machine(capacity=8)
    res = engine.run_scenario(engine.Scenario(plan, horizon_days=20, replications=30), dm)
    r = res.replications
    assert (r["units_sold"] + r["lost_sales"] == r["customers"]).all()
    assert (r["first_choice_sales"] + r["substitute_sales"] == r["units_sold"]).all()


def test_no_substitution_when_everyone_walks_away():
    plan, dm = _machine(capacity=3)
    res = engine.run_scenario(engine.Scenario(plan, walk_away_prob=1.0, horizon_days=20, replications=20), dm)
    assert res.replications["substitute_sales"].sum() == 0
    assert res.replications["lost_sales"].sum() > 0


def test_large_shelf_with_daily_restock_serves_all_demand():
    plan, dm = _machine(capacity=500)
    res = engine.run_scenario(engine.Scenario(plan, restock_every_days=1, horizon_days=20, replications=20), dm)
    assert res.replications["fill_rate"].min() == 1.0


def test_common_random_numbers_keep_demand_identical_across_scenarios():
    plan, dm = _machine(capacity=5)
    a = engine.run_scenario(engine.Scenario(plan, walk_away_prob=0.2, horizon_days=15, replications=10), dm)
    b = engine.run_scenario(engine.Scenario(plan, walk_away_prob=0.9, horizon_days=15, replications=10), dm)
    assert (a.replications["customers"] == b.replications["customers"]).all()
    again = engine.run_scenario(engine.Scenario(plan, walk_away_prob=0.2, horizon_days=15, replications=10), dm)
    pd.testing.assert_frame_equal(a.replications, again.replications)


def test_restock_visits_follow_weekday_schedule():
    plan, dm = _machine()
    res = engine.run_scenario(engine.Scenario(plan, horizon_days=14, replications=2), dm)
    # Monday start, Mon-Fri service, day 0 not counted: 4 + 5 visits
    assert (res.replications["restock_visits"] == 9).all()


def test_missing_demand_parameters_are_rejected():
    plan, dm = _machine()
    plan.loc[0, "product_id"] = 99
    with pytest.raises(ValueError, match="no demand parameters"):
        engine.run_scenario(engine.Scenario(plan, replications=1), dm)


def test_common_weekend_level_widens_weekend_demand_and_links_saturday_and_sunday():
    weekday = np.arange(14) % 7  # two weeks starting Monday
    params = pd.DataFrame({"product_id": [1, 2], "mean_daily": [6.0, 3.0], "shape": [20.0, 20.0]})
    flat, common = engine.DemandModel(params, 0.5), engine.DemandModel(params, 0.5, weekend_sd=0.4)
    ids, lam, shape = np.array([1, 2]), np.array([6.0, 3.0]), np.array([20.0, 20.0])
    a = np.stack([engine.draw_demand(ids, lam, shape, weekday, flat, 7, r) for r in range(3000)])
    b = np.stack([engine.draw_demand(ids, lam, shape, weekday, common, 7, r) for r in range(3000)])
    sat, sun = 5, 6
    assert b[:, sat].sum(axis=1).mean() == pytest.approx(a[:, sat].sum(axis=1).mean(), rel=0.05)  # mean kept
    assert b[:, sat].sum(axis=1).var() > 1.5 * a[:, sat].sum(axis=1).var()
    # one level per weekend: Saturday and Sunday move together, products move together
    assert np.corrcoef(b[:, sat].sum(axis=1), b[:, sun].sum(axis=1))[0, 1] > 0.2
    assert abs(np.corrcoef(a[:, sat].sum(axis=1), a[:, sun].sum(axis=1))[0, 1]) < 0.1
    assert np.corrcoef(b[:, sat, 0], b[:, sat, 1])[0, 1] > 0.1
    # weekdays keep the independent model
    assert b[:, 0].sum(axis=1).var() == pytest.approx(a[:, 0].sum(axis=1).var(), rel=0.15)
