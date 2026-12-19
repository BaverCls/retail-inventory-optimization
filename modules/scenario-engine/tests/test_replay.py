import numpy as np
import pandas as pd
import pytest

from simulation import data, engine, replay, report4
from simulation.report4 import solve_p


def _dataset(stock=(10, 10)):
    """Three night visits; slot B switches from product 2 to product 3 at the last one."""
    visits = pd.DataFrame({"visit_id": [1, 2, 3],
                           "visited_at": pd.to_datetime(["2008-01-07 02:00", "2008-01-08 02:00", "2008-01-09 02:00"])})
    rows = [
        # visit, slot, product, arrival, end, sold, changed
        (1, "T1-C1", 1, 0, stock[0], 0, False),
        (1, "T1-C2", 2, 0, stock[1], 0, False),
        (2, "T1-C1", 1, stock[0] - 4, stock[0], 4, False),
        (2, "T1-C2", 2, 0, stock[1], stock[1], False),
        (3, "T1-C1", 1, stock[0] - 3, stock[0], 3, False),
        (3, "T1-C2", 3, stock[1] - 2, stock[1], 2, True),
    ]
    slots = pd.DataFrame(rows, columns=["visit_id", "slot_id", "product_id", "arrival_stock", "end_stock",
                                        "units_sold", "product_changed"])
    slots = slots.assign(capacity=stock[0], par_level=stock[0], unit_price=1.0, unit_cost=0.4,
                         empty_on_arrival=slots["arrival_stock"] == 0)
    products = pd.DataFrame({"product_id": [1, 2, 3], "name": ["a", "b", "c"], "category": ["x", "x", "y"]})
    return data.Dataset(visits=visits, slots=slots, products=products)


def _demand(mean=(3.0, 2.0, 1.0)):
    params = pd.DataFrame({"product_id": [1, 2, 3], "mean_daily": list(mean), "shape": [5.0, 5.0, 5.0]})
    return engine.DemandModel(params, weekend_factor=0.5)


def test_sales_are_attributed_to_the_product_that_was_in_the_slot():
    inp = replay.build_replay_input(_dataset(), pd.Timestamp("2008-01-01"), pd.Timestamp("2008-02-01"))
    assert len(inp.events) == 3
    obs = inp.observed.set_index(["event_id", "product_id"])
    assert obs.loc[(2, 2), "units_sold"] == 10 and bool(obs.loc[(2, 2), "empty_on_arrival"])
    # at visit 3 slot B held product 2 during the interval, even though product 3 replaced it
    assert obs.loc[(3, 2), "units_sold"] == 2
    assert (3, 3) not in obs.index
    assert replay.observed_event_totals(inp).tolist() == [14, 5]


def test_large_shelf_serves_every_customer_without_stockouts():
    inp = replay.build_replay_input(_dataset(stock=(500, 500)), pd.Timestamp("2008-01-01"), pd.Timestamp("2008-02-01"))
    res = replay.simulate_replay(inp, _demand(), walk_away_prob=0.3, replications=20)
    assert not res.empty.any()
    assert res.lost.sum() == 0
    np.testing.assert_array_equal(res.sold, res.first_choice)


def test_sales_never_exceed_the_stock_left_by_the_previous_visit():
    inp = replay.build_replay_input(_dataset(stock=(3, 2)), pd.Timestamp("2008-01-01"), pd.Timestamp("2008-02-01"))
    res = replay.simulate_replay(inp, _demand(mean=(8.0, 8.0, 8.0)), walk_away_prob=0.0, replications=50)
    assert (res.event_totals() <= 5).all()
    assert res.empty[:, :, :2].mean() > 0.9  # both products sell out almost always


def test_walk_away_one_means_no_substitution_and_runs_are_reproducible():
    inp = replay.build_replay_input(_dataset(stock=(3, 2)), pd.Timestamp("2008-01-01"), pd.Timestamp("2008-02-01"))
    a = replay.simulate_replay(inp, _demand(), walk_away_prob=1.0, replications=30)
    b = replay.simulate_replay(inp, _demand(), walk_away_prob=1.0, replications=30)
    np.testing.assert_array_equal(a.sold, a.first_choice)
    np.testing.assert_array_equal(a.sold, b.sold)


def test_replay_rejects_products_without_demand_parameters():
    inp = replay.build_replay_input(_dataset(), pd.Timestamp("2008-01-01"), pd.Timestamp("2008-02-01"))
    dm = engine.DemandModel(_demand().params.iloc[:2], weekend_factor=0.5)
    with pytest.raises(ValueError, match="no demand parameters"):
        replay.simulate_replay(inp, dm, walk_away_prob=0.5, replications=1)


def test_solve_p_interpolates_the_crossing_and_its_range():
    grid = np.linspace(0, 1, 11)
    mean = 100 - 20 * grid  # moment falls as p rises
    sol = solve_p(grid, mean, np.full_like(grid, 2.0), observed=91.0)
    assert sol["p_hat"] == pytest.approx(0.45)
    assert sol["p_low"] == pytest.approx(0.3) and sol["p_high"] == pytest.approx(0.6)


def test_crossing_interpolates_a_rising_curve():
    from simulation.report4 import crossing
    grid = np.array([0.0, 0.1, 0.2])
    assert crossing(grid, np.array([-2.0, -1.0, 1.0])) == pytest.approx(0.15)
    assert np.isnan(crossing(grid, np.array([1.0, 2.0, 3.0])))


def test_temporal_validation_freezes_all_parameters_before_evaluation(monkeypatch):
    ds = _dataset()
    training_input, evaluation_input = object(), object()
    original_demand, fitted_demand = _demand(), engine.DemandModel(_demand().params, 0.6, weekend_sd=0.25)
    estimates, replay_result = object(), object()
    weekly = pd.DataFrame({"observed": [1]})

    def build_input(dataset, start, end):
        assert dataset is ds
        windows = {
            (report4.CAL_START, report4.SPLIT): training_input,
            (report4.SPLIT, report4.CAL_END): evaluation_input,
        }
        return windows[start, end]

    def fit(dataset, start, end):
        assert (dataset, start, end) == (ds, report4.CAL_START, report4.SPLIT)
        return original_demand, estimates

    def calibrate(inp, est, demand_model, replications):
        assert (inp, est, demand_model, replications) == (training_input, estimates, original_demand, 12)
        return fitted_demand, {"p": 0.8}, None, None, None

    def evaluate(inp, demand_model, p, replications):
        assert (inp, demand_model, p, replications) == (evaluation_input, fitted_demand, 0.8, 12)
        return replay_result

    monkeypatch.setattr(replay, "build_replay_input", build_input)
    monkeypatch.setattr(report4, "fit_demand", fit)
    monkeypatch.setattr(report4, "calibrate_replay", calibrate)
    monkeypatch.setattr(replay, "simulate_replay", evaluate)
    monkeypatch.setattr(report4, "weekly_table", lambda *_: weekly)
    result, parameters = report4.temporal_validation(ds, 12)

    assert result is weekly
    assert parameters["calibration_window"][1] == parameters["evaluation_window"][0]
    assert parameters["walk_away_prob"] == 0.8
    assert parameters["weekend_sd"] == 0.25
