from datetime import date, datetime
from decimal import Decimal
from math import isfinite
from types import SimpleNamespace
from uuid import UUID

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from statsmodels.tools.sm_exceptions import ConvergenceWarning

from app import historical_forecasting
from app.db.session import get_session
from app.forecasting import ForecastFitError, WEEK
from app.main import app
from app.models.forecast import ForecastRun
from app.models.retail import Base, Product, SlotVisit, Visit, WeeklyProductSale
from app.optimization import OptimizationInputError
from app.schemas.historical_forecast import HandoffRow
from app.forecast_features import DirectFeatures, WeeklyObservation, abc_classes, continuous_history
from app.forecast_metrics import common_metric_rows, metric_rows, score
from app.schemas.optimization import ForecastDemoInputs
from app.services.optimization import run_optimization
from app.services.historical_forecasting import planning_result, planning_window, run_report4
from app.services.historical_forecast_reads import product_mae_ties

FIRST = date(2024, 1, 1)
ROOT = "/api/v1/forecasting/report-4/runs"


def sales(count: int, start: date = FIRST, offset: int = 0):
    return {start + WEEK * i: WeeklyObservation((i * 7 + offset) % 11, Decimal("1.20"), Decimal(4), i % 5 == 0)
            for i in range(count)}


def test_calendar_history_distinguishes_zero_gaps_entry_and_exit():
    series = {FIRST: WeeklyObservation(2), FIRST + 2 * WEEK: WeeklyObservation(0),
              FIRST + 3 * WEEK: WeeklyObservation(4)}
    assert [row.units for row in continuous_history(series, FIRST + 3 * WEEK)] == [0, 4]
    assert not continuous_history(series, FIRST - WEEK)
    assert not continuous_history(series, FIRST + WEEK)
    assert not continuous_history(series, FIRST + 4 * WEEK)


def test_retrospective_exclusions_do_not_change_pretest_candidates_or_training_facts():
    targets = [FIRST + i * WEEK for i in range(26, 39)]
    catalog = {1: sales(39), 2: sales(38), 3: sales(39, start=FIRST + WEEK), 4: sales(39)}
    rows = historical_forecasting.cohort(catalog, targets, {1, 2, 3})
    assert rows[1]["evaluation_eligible"]
    assert rows[2]["planning_candidate"] and rows[2]["exclusion_reason"] == "incomplete_test_observations"
    assert rows[3]["exclusion_reason"] == "insufficient_initial_history"
    assert rows[4]["exclusion_reason"] == "not_at_pretest_visit"
    before = rows[1]
    for week in targets:
        catalog[1][week] = WeeklyObservation(0, Decimal(999), Decimal(99999), True)
    catalog[1].pop(targets[-1])
    after = historical_forecasting.cohort(catalog, targets, {1, 2, 3})[1]
    assert not after["evaluation_eligible"]
    for key in ("planning_candidate", "abc_training", "mase_scale", "zero_share_train",
                "stockout_flagged_training_week_share"):
        assert before[key] == after[key]


@pytest.mark.parametrize("horizon", [1, 4])
def test_future_sales_prices_flags_and_new_products_cannot_change_features_training_or_predictions(horizon):
    origin = FIRST + 46 * WEEK
    target = origin + horizon * WEEK
    catalog = {1: sales(55), 2: sales(52, offset=3)}
    catalog[1][origin] = WeeklyObservation(0, None, Decimal(0), True)
    before = {pid: DirectFeatures(dict(series)) for pid, series in catalog.items()}
    expected = before[1].at(target, horizon)
    assert expected[f"lag{horizon}"] == 0
    assert expected["price"] == 1.2
    assert expected["rm4"] == np.mean([catalog[1][origin - i * WEEK].units for i in range(4)])
    for series in catalog.values():
        for week in list(series):
            if week > origin:
                series[week] = WeeklyObservation(9000, Decimal(999), Decimal(999), True)
    catalog[3] = sales(10, start=origin + WEEK)
    after = {pid: DirectFeatures(series) for pid, series in catalog.items()}
    assert after[1].at(target, horizon) == expected
    pd.testing.assert_frame_equal(historical_forecasting.training_rows(before, origin, horizon),
                                  historical_forecasting.training_rows(after, origin, horizon))
    first = historical_forecasting.pooled_predictions(before, [1, 2], target, horizon)
    second = historical_forecasting.pooled_predictions(after, [1, 2], target, horizon)
    assert first == second
    assert all(value >= 0 and isfinite(value) for value in first.values())


def test_naive_seasonal_fallback_and_variant_at_origin():
    target = FIRST + 52 * WEEK
    assert historical_forecasting.baseline_predictions({FIRST: WeeklyObservation(0)}, target, [8]) == (8, 0, False)
    assert historical_forecasting.baseline_predictions({}, target, [8]) == (8, 8, True)
    assert historical_forecasting.holt_variant(103) == "damped_holt"
    assert historical_forecasting.holt_variant(104) == "seasonal_holt_winters"


def test_four_week_origins_are_checked_independently(monkeypatch):
    series = sales(39)
    targets = [FIRST + i * WEEK for i in range(26, 39)]
    monkeypatch.setattr(historical_forecasting, "pooled_predictions",
                        lambda _features, pids, _target, _h: dict.fromkeys(pids, 1.0))
    monkeypatch.setattr(historical_forecasting, "fit_holt", lambda _units, h: ([1.0] * h, np.array([0])))
    points = historical_forecasting.evaluation_points({1: series}, historical_forecasting.cohort({1: series}, targets, {1}), targets)
    assert len(points) == 104
    assert all(row["target_week"] - row["origin_week"] == row["horizon"] * WEEK for row in points)
    assert {row["target_week"] for row in points if row["status"] == "ineligible"} == set(targets[:3])
    assert {row["horizon"] for row in points if row["status"] == "ineligible"} == {4}
    assert all(row["predicted_units"] is None for row in points if row["status"] == "ineligible")


def test_holt_reports_convergence_and_invalid_values(monkeypatch):
    class FailingFit:
        def __init__(self, *_args, **_kwargs):
            pass

        def fit(self, **kwargs):
            import warnings
            assert kwargs == {"method": "L-BFGS-B", "minimize_kwargs": {"options": {"maxfun": 60_000}}}
            warnings.warn("test convergence", ConvergenceWarning)
    monkeypatch.setattr(historical_forecasting, "ExponentialSmoothing", FailingFit)
    with pytest.raises(ForecastFitError, match="did_not_converge"):
        historical_forecasting.fit_holt([1, 2] * 20, 1)
    with pytest.raises(ForecastFitError, match="invalid_predictions"):
        historical_forecasting.nonnegative([float("nan")], 1)
    assert historical_forecasting.nonnegative([-2.0, 0.0], 2) == [0.0, 0.0]


@pytest.mark.parametrize(("success", "loss", "residual", "reason"), [
    (False, 10, 0, "did_not_converge"),
    (True, float("inf"), 0, "numerical_fit_error"),
    (True, 10, float("nan"), "invalid_residuals"),
    (True, 10, 0, None),
])
def test_holt_accepts_only_successful_finite_fits(monkeypatch, success, loss, residual, reason):
    units = [1, 2] * 52

    def fit_model(history, **settings):
        assert history.tolist() == units
        assert settings == dict(trend="add", damped_trend=True, initialization_method="estimated",
                                seasonal="add", seasonal_periods=52)
        return SimpleNamespace(fit=lambda **_opts: SimpleNamespace(
            mle_retvals=SimpleNamespace(success=success),
            sse=loss, resid=np.repeat(residual, len(units)), forecast=lambda horizon: [2.5] * horizon,
        ))

    monkeypatch.setattr(historical_forecasting, "ExponentialSmoothing", fit_model)
    if reason:
        with pytest.raises(ForecastFitError, match=reason):
            historical_forecasting.fit_holt(units, 4)
    else:
        values, residuals = historical_forecasting.fit_holt(units, 4)
        assert values == [2.5] * 4 and len(residuals) == len(units)


def test_abc_uses_inclusive_workbook_thresholds_and_training_cutoff():
    catalog = {
        1: {FIRST: WeeklyObservation(10, revenue=Decimal(80)), FIRST + WEEK: WeeklyObservation(50, revenue=Decimal(99))},
        2: {FIRST: WeeklyObservation(4, revenue=Decimal(15))},
        3: {FIRST: WeeklyObservation(1, revenue=Decimal(5))},
    }
    assert abc_classes(catalog, FIRST) == {1: "A", 2: "B", 3: "C"}
    assert abc_classes(catalog, FIRST + WEEK) == {1: "B", 2: "C", 3: "C"}


def test_hand_calculated_metrics_and_failed_coverage():
    rows = [
        dict(product_id=1, actual_units=4, predicted_units=6.0, status="ok"),
        dict(product_id=1, actual_units=0, predicted_units=2.0, status="fallback"),
        dict(product_id=2, actual_units=6, predicted_units=5.0, status="ok"),
        dict(product_id=2, actual_units=4, predicted_units=None, status="failed"),
    ]
    metrics = score(rows, {1: 2, 2: 4})
    assert metrics["mae"] == pytest.approx(5 / 3)
    assert metrics["mase"] == (1 + 0.25) / 2
    assert metrics["mape"] == pytest.approx((0.5 + 1 / 6) / 2)
    assert (metrics["wape"], metrics["bias"]) == (0.5, 0.3)
    assert (metrics["mape_count"], metrics["zero_actual_count"], metrics["failed_count"], metrics["fallback_count"]) == (2, 1, 1, 1)
    zero = score([rows[1]], {1: None})
    assert zero["mae"] == 2
    assert all(zero[metric] is None for metric in ("mase", "mape", "wape", "bias"))
    assert zero["undefined"]["wape"] == "zero_paired_actual_total"
    assert score([rows[3]], {})["undefined"]["mae"] == "no_paired_predictions"


def test_subgroups_keep_stockouts_and_ties_explicit():
    products = {1: dict(intermittent=True, abc_retrospective="A", abc_training="B", mase_scale=2)}
    points = [
        dict(product_id=1, horizon=1, model="naive", stockout_flagged=flag, holt_variant="damped_holt",
             actual_units=4, predicted_units=value, status="ok")
        for flag, value in [(True, 8), (False, 4)]
    ]
    groups = {(row["scope"], row["group_key"]): row["metrics"] for row in metric_rows(points, products)}
    assert groups["stockout", "unflagged"]["mae"] == 0
    assert groups["stockout", "flagged"]["mae"] == 4
    assert groups["abc_retrospective", "A"]["scheduled_count"] == 2
    assert groups["abc_training", "B"]["scheduled_count"] == 2
    rows = [SimpleNamespace(model=model, metrics=dict(mae=mae, paired_count=13, scheduled_count=13))
            for model, mae in zip(historical_forecasting.MODELS, (2.0, 1.0, 1.0, 3.0), strict=True)]
    assert product_mae_ties(rows) == ["seasonal_naive", "holt_winters"]
    rows[0].metrics["paired_count"] = 12
    assert product_mae_ties(rows) == []


def test_common_metrics_use_identical_observations_and_keep_zero_predictions():
    products = {1: dict(intermittent=False, abc_retrospective="A", abc_training="B", mase_scale=2)}
    points = [
        dict(
            product_id=1, horizon=1, model=model, target_week=week, stockout_flagged=failed,
            holt_variant="damped_holt", actual_units=5 if failed else 0,
            predicted_units=None if failed and model == "holt_winters" else 0,
            status="failed" if failed and model == "holt_winters" else "ok",
        )
        for week, failed in [(FIRST, False), (FIRST + WEEK, True)]
        for model in historical_forecasting.MODELS
    ]
    available = {row["model"]: row["metrics"] for row in metric_rows(points, products) if row["scope"] == "overall"}
    shared = common_metric_rows(points, products, set(historical_forecasting.MODELS))
    assert available["holt_winters"]["failed_count"] == 1
    assert available["naive"]["paired_count"] == 2 and available["naive"]["mae"] == 2.5
    for scope in ("overall", "product", "stockout"):
        rows = [row for row in shared if row["scope"] == scope]
        assert len(rows) == 4
        assert all(row["metrics"]["paired_count"] == 1 and row["metrics"]["mae"] == 0 for row in rows)
        assert all(row["metrics"]["wape"] is None for row in rows)


def test_planning_is_fixed_origin_and_uses_population_residual_standard_deviation(monkeypatch):
    origin = FIRST + WEEK * 60
    targets = [origin + i * WEEK for i in range(1, 14)]
    series = sales(75)
    recent = [SimpleNamespace(unit_price=Decimal("1.2500"), unit_cost=Decimal(".4000"),
                              capacity=15, empty_on_arrival=index == 0) for index in range(3)]
    def fit(history, horizon):
        assert len(history) == 61 and horizon == 13 and max(history) < 100
        return list(range(13)), np.arange(61)
    monkeypatch.setattr("app.services.historical_forecasting.fit_holt", fit)
    expected, values = planning_result(series, origin, targets, recent, 2)
    for week in targets:
        series[week] = WeeklyObservation(100, Decimal(99), Decimal(1000), True)
    assert planning_result(series, origin, targets, recent, 2) == (expected, values)
    assert [row["target_week"] for row in values] == targets
    assert (expected["forecast_week"], expected["forecast_total"], expected["slots_observed"]) == (6, 78, 2)
    assert expected["sigma_week"] == pytest.approx(np.std(np.arange(9, 61), ddof=0))
    assert expected["residual_count"] == 52
    assert expected["unit_margin"] == Decimal(".85")


def test_planning_visit_and_eight_week_inputs_exclude_test_and_older_visits():
    cutoff = datetime(2008, 11, 24)
    earlier = SimpleNamespace(visit_id=1, product_id=50, visited_at=cutoff - 9 * WEEK)
    included = SimpleNamespace(visit_id=2, product_id=2, visited_at=cutoff - 8 * WEEK)
    last = SimpleNamespace(visit_id=3, product_id=3, visited_at=cutoff - WEEK)
    test = SimpleNamespace(visit_id=4, product_id=4, visited_at=cutoff)
    visit, slots, recent, rate = planning_window([earlier, included, last, test], cutoff)
    assert visit == last
    assert dict(slots) == {3: 1}
    assert set(recent) == {2, 3}
    assert rate == 2 / 8


def test_assortment_readiness_accepts_zero_and_rejects_missing_forecast():
    row = HandoffRow.model_construct(
        planning_status="ok", actual_method="damped_holt", forecast_week=0.0,
        forecast_total=0.0, sigma_week=0.0, residual_count=26, slots_observed=1,
        slot_capacity=Decimal(12), unit_price=Decimal(1), unit_cost=Decimal("0.50"),
        unit_margin=Decimal("0.50"),
    )
    assert row.assortment_input_ready
    assert not row.model_copy(update={"forecast_total": None}).assortment_input_ready
    assert not row.model_copy(update={"planning_status": "failed"}).assortment_input_ready


def test_run_persistence_and_api_keep_prototype_and_planning_protocols_independent(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'historical_forecasting.sqlite'}")
    Base.metadata.create_all(engine)
    catalog = sales(46)
    anchor = max(catalog)
    origin = anchor - 13 * WEEK
    old_id = UUID("a57bb067-66b5-442b-b49c-2a9072710bba")
    with engine.begin() as connection:
        connection.execute(Product.__table__.insert(), dict(product_id=1, name="Snack", category="Food", manufacturer="Demo"))
        connection.execute(Visit.__table__.insert(), dict(
            visit_id=1, pos_id=9561, visited_at=datetime.combine(origin, datetime.min.time()),
            elapsed_days=4, reported_sellouts=0, reported_units_sold=2, reported_revenue=2,
        ))
        connection.execute(SlotVisit.__table__.insert(), dict(
            visit_id=1, slot_id="A1", product_id=1, tray_number=1, column_number=1, capacity=12,
            par_level=12, arrival_stock=10, counted_arrival_stock=10, units_added=2, units_removed=0,
            units_spoiled=0, ending_stock=12, units_sold=2, unit_price=1, unit_cost=.4,
            empty_on_arrival=False, product_changed=False,
        ))
        connection.execute(WeeklyProductSale.__table__.insert(), [
            dict(product_id=1, week_start=week, units_sold=row.units, revenue=row.units,
                 gross_profit=row.units / 2, units_spoiled=0, slot_observations=1,
                 empty_on_arrival_count=int(row.stockout_flagged), distinct_slots=1,
                 average_slot_capacity=12, average_unit_price=1)
            for week, row in catalog.items()
        ])
        connection.execute(ForecastRun.__table__.insert(), dict(
            run_id=old_id, created_at=datetime.now(), anchor_week=anchor,
            horizon_weeks=4, holdout_weeks=8, settings={"implementation": "weekly-v1"},
        ))

    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app) as client:
            assert client.get(ROOT).json() == []
            saved = run_report4(engine)
            run = ROOT + "/" + saved["run_id"]
            assert client.get(ROOT).json()[0]["protocol"] == historical_forecasting.PROTOCOL
            assert client.get(run).json()["products"][0]["first_observed_week"] == FIRST.isoformat()
            assert client.get(run + "/evaluation?horizon=2").status_code == 422
            assert client.get(run + "/evaluation?product_id=2").status_code == 404
            assert client.get(ROOT + "/" + str(old_id)).status_code == 404
            assert client.get("/api/v1/forecasts/1?run_id=" + saved["run_id"]).status_code == 404
            evaluation = client.get(run + "/evaluation?horizon=4&product_id=1").json()
            assert evaluation["horizon"] == 4 and len(evaluation["points"]) == 52
            common = [row for row in evaluation["common_metrics"] if row["scope"] == "product"]
            assert len(common) == 4
            assert {row["metrics"]["paired_count"] for row in common} == {13}
            assert min(row["origin_week"] for row in evaluation["points"]) == (origin - 3 * WEEK).isoformat()
            handoff = client.get(run + "/handoff").json()
            planning = client.get(run + "/products/1/planning").json()
            assert handoff["currency"] is None and handoff["residual_ddof"] == 0
            assert handoff["planning_cutoff"] == datetime.combine(origin + WEEK, datetime.min.time()).isoformat()
            assert handoff["products"] == [planning["product"]]
            assert handoff["products"][0]["abc_class"] == planning["product"]["abc_class"]
            assert handoff["products"][0]["assortment_input_ready"]
            assert planning["planning_origin"] == origin.isoformat()
            assert all("actual_units" not in row for row in planning["values"])
    finally:
        app.dependency_overrides.pop(get_session)
    with engine.connect() as connection:
        assert connection.scalars(select(ForecastRun.run_id)).all() == [old_id]
    with pytest.raises(OptimizationInputError, match="Source forecast run does not exist"):
        run_optimization(engine, ForecastDemoInputs(mode="forecast_demo", total_capacity=20),
                         forecast_run_id=UUID(saved["run_id"]))
    engine.dispose()
