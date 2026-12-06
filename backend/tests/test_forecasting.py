"""Focused regression checks for fitting, chronology, persistence and the read API."""

from datetime import date, datetime
from math import sin
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.forecasting import (
    HOLDOUT_WEEKS, WEEK, ForecastFitError, Metrics, Observation,
    boosting_training_rows, compare, contiguous_tail, evaluate, evaluation_split,
    model_settings, naive_scale, predict,
)
from app.main import app
from app.models.forecast import ForecastProduct, ForecastValue
from app.models.retail import Base
from app.services.forecasting import result_for_product, run_forecasts
from app.services.ingestion import load_dataset
from app.services.preprocessing import Dataset

FIRST_WEEK = date(2024, 1, 1)


def observations(length: int, start: date = FIRST_WEEK) -> list[Observation]:
    return [Observation(start + WEEK * index, 5 + (index * 7) % 11) for index in range(length)]


def test_contiguous_window_keeps_observed_zero_without_filling_missing_weeks():
    weeks = [
        Observation(FIRST_WEEK, 3),
        Observation(FIRST_WEEK + 2 * WEEK, 0),
        Observation(FIRST_WEEK + 3 * WEEK, 4),
    ]
    assert contiguous_tail(weeks) == weeks[1:]


def test_holdout_is_last_eight_weeks_and_short_history_is_ineligible():
    series = observations(24)
    training, holdout = evaluation_split(series)
    assert training == series[:16]
    assert holdout == series[16:]
    assert training[-1].week + WEEK == holdout[0].week
    assert evaluation_split(series[1:]) is None


def test_orchestration_does_not_use_holdout_targets_until_future_refit(monkeypatch):
    series = observations(24)
    changed_holdout = series[:16] + [Observation(row.week, 999) for row in series[16:]]
    fit_inputs = []

    def capture_prediction(model, history, horizon, config):
        fit_inputs.append((model, horizon, list(history)))
        return [float(history[-1])] * horizon

    monkeypatch.setattr("app.services.forecasting.predict", capture_prediction)
    first, _, _ = result_for_product(uuid4(), 101, series, True, series[-1].week, 4)
    second, _, _ = result_for_product(uuid4(), 101, changed_holdout, True, series[-1].week, 4)

    evaluation_inputs = [item for item in fit_inputs if item[1] == HOLDOUT_WEEKS]
    future_inputs = [item for item in fit_inputs if item[1] == 4]
    assert evaluation_inputs[:2] == evaluation_inputs[2:]
    assert all(item[2] == [row.units for row in series[:16]] for item in evaluation_inputs)
    assert all(item[2] == [row.units for row in series] for item in future_inputs[:2])
    assert all(item[2] == [row.units for row in changed_holdout] for item in future_inputs[2:])
    assert first["mase_scale"] == second["mase_scale"]


def test_boosting_features_use_only_sales_strictly_before_each_target():
    settings = model_settings("gradient_boosting", 6)
    features, targets = boosting_training_rows([1, 2, 3, 4, 90, 110], settings)
    assert features == [[4, 3, 1, 2.5], [90, 4, 2, 24.75]]
    assert targets == [90, 110]
    changed, _ = boosting_training_rows([1, 2, 3, 4, 999, 111], settings)
    assert changed[0] == features[0]


def test_mape_skips_zero_actual_but_mase_includes_its_error():
    scale = naive_scale([2, 6, 4])
    assert scale == 3
    result = evaluate([0, 10, 20], [3, 9, 18], scale)
    assert result.mape == pytest.approx(10.0)
    assert result.mase == pytest.approx(2 / 3)


def test_zero_actuals_and_constant_training_report_undefined_metrics():
    assert evaluate([0, 0], [1, 0], naive_scale([4, 4, 4])) == Metrics(None, None)
    assert evaluate([0, 0], [1, 0], 1) == Metrics(None, 0.5)


def test_holt_winters_uses_seasonality_only_with_two_training_cycles():
    for length, season_length in ((26, None), (110, 52)):
        history = [int(20 + index / 20 + 5 * sin(index / 8) + index % 3) for index in range(length)]
        settings = model_settings("holt_winters", len(history))
        assert settings["seasonal_periods"] == season_length
        forecast = predict("holt_winters", history, 4, settings)
        assert len(forecast) == 4 and all(0 <= value < 100 for value in forecast)


def test_gradient_boosting_refits_deterministically_and_predicts_multiple_weeks():
    history = [row.units for row in observations(24)]
    settings = model_settings("gradient_boosting", len(history))
    expected = predict("gradient_boosting", history, 4, settings)
    assert len(expected) == 4 and all(0 <= value <= max(history) for value in expected)
    assert predict("gradient_boosting", history, 4, settings) == expected
    assert predict("gradient_boosting", history, 1, settings) == expected[:1]


def test_comparison_needs_two_models_and_uses_mase_before_mape():
    assert compare({"holt_winters": Metrics(50, 1), "gradient_boosting": Metrics(5, 2)}) == (
        "holt_winters", "lower_mase",
    )
    assert compare({"holt_winters": Metrics(50, None), "gradient_boosting": Metrics(5, None)}) == (
        "gradient_boosting", "lower_mape_only",
    )
    assert compare({"holt_winters": Metrics(5, 1), "gradient_boosting": Metrics(5, 1)}) == (
        None, "metrics_tied",
    )
    assert compare({"gradient_boosting": Metrics(5, 1)}) == (None, "model_failed")


def test_failed_estimator_preserves_the_other_model_and_skips_its_own_future(monkeypatch):
    def controlled_predict(name, history, horizon, config):
        if name == "holt_winters":
            raise ForecastFitError("did_not_converge")
        return [0.0] * horizon

    monkeypatch.setattr("app.services.forecasting.predict", controlled_predict)
    series = observations(24)
    product, models, points = result_for_product(uuid4(), 101, series, True, series[-1].week, 4)
    assert product["preferred_model"] is None and product["comparison_reason"] == "model_failed"
    assert [(m["evaluation_status"], m["future_status"]) for m in models] == [
        ("failed", "skipped"), ("ok", "ok"),
    ]
    assert {row["model"] for row in points} == {"gradient_boosting"}


@pytest.fixture(scope="module")
def stored_run(tmp_path_factory):
    path = tmp_path_factory.mktemp("forecast") / "demo.sqlite"
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    anchor = FIRST_WEEK + 24 * WEEK
    products = [
        dict(product_id=pid, name=name, category="Sample", manufacturer="Demo")
        for pid, name in ((101, "Active"), (202, "Departed"), (303, "New"))
    ]
    visits = [dict(
        visit_id=1, pos_id=9561, visited_at=datetime.combine(anchor, datetime.min.time()),
        elapsed_days=0, reported_sellouts=0, reported_units_sold=0, reported_revenue=0,
    )]
    slots = [
        dict(visit_id=1, slot_id=f"T1-C{column}", product_id=pid,
             tray_number=1, column_number=column, capacity=10, par_level=10,
             arrival_stock=1, counted_arrival_stock=1, units_added=1, units_removed=0,
             units_spoiled=0, ending_stock=2, units_sold=1, unit_price=1, unit_cost=0.5,
             empty_on_arrival=False, product_changed=False, quality_flags=None)
        for column, pid in enumerate((101, 303), 1)
    ]
    weekly = [
        dict(product_id=pid, week_start=row.week, units_sold=row.units, revenue=row.units,
             gross_profit=row.units / 2, units_spoiled=0, slot_observations=1,
             empty_on_arrival_count=0, distinct_slots=1, average_slot_capacity=10,
             average_unit_price=1)
        for pid, series in ((101, observations(25)), (202, observations(24)),
                            (303, observations(10, anchor - 9 * WEEK)))
        for row in series
    ]
    dataset = Dataset(products, visits, slots, weekly, {}, {})
    load_dataset(engine, dataset)
    run = run_forecasts(engine, horizon=3)
    yield engine, dataset, run
    engine.dispose()


def test_persisted_run_survives_canonical_reload_and_separates_forecast_kinds(stored_run):
    engine, dataset, run = stored_run
    assert run["products"] == 3
    assert run["value_counts"] == {"evaluation": 32, "future": 6}
    load_dataset(engine, dataset)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ForecastProduct)) == 3
        key = UUID(run["run_id"])
        future = session.scalars(select(ForecastValue).where(
            ForecastValue.run_id == key, ForecastValue.kind == "future"
        )).all()
        assert len(future) == 6 and {point.product_id for point in future} == {101}
        assert all(point.actual_units is None for point in future)
        assert min(point.week_start for point in future) == FIRST_WEEK + 25 * WEEK


def test_api_reads_saved_results_and_reports_unknown_and_ineligible_products(stored_run):
    engine, _, run = stored_run
    newer = run_forecasts(engine, product_id=101, horizon=2)

    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app) as client:
            catalog = client.get("/api/v1/forecasts")
            assert catalog.status_code == 200
            assert [item["run"]["run_id"] for item in catalog.json()] == [
                newer["run_id"], run["run_id"], run["run_id"],
            ]
            response = client.get("/api/v1/forecasts/101/evaluation", params={"run_id": run["run_id"]})
            assert response.status_code == 200
            evaluation = response.json()
            assert evaluation["kind"] == "evaluation"
            assert len(evaluation["points"]) == 2 * HOLDOUT_WEEKS
            assert all(point["actual_units"] is not None for point in evaluation["points"])
            future = client.get("/api/v1/forecasts/101/future").json()
            assert len(future["points"]) == 4 and future["kind"] == "future"
            assert client.get("/api/v1/forecasts/202/future").json()["points"] == []
            short = client.get("/api/v1/forecasts/303")
            assert short.status_code == 200
            assert short.json()["comparison_reason"] == "insufficient_history"
            assert client.get("/api/v1/forecasts/0").status_code == 404
            assert client.get("/api/v1/forecasts/101?run_id=bad").status_code == 422
    finally:
        app.dependency_overrides.pop(get_session)
