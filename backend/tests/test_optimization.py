from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from itertools import combinations
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.main import app
from app.models.forecast import ForecastModel, ForecastProduct, ForecastRun, ForecastValue
from app.models.optimization import OptimizationRun, OptimizationSelection
from app.models.retail import Base
from app.optimization import Candidate, KnapsackInput, OptimizationInputError, compare
from app.schemas.optimization import MANIFEST, ExplicitInputs, ForecastDemoInputs, Provenance, Source
from app.services.ingestion import load_dataset
from app.services.optimization import run_optimization
from app.services.optimization_reads import run_detail
from app.services.preprocessing import Dataset

ANCHOR = date(2009, 2, 16)
WEEK = timedelta(weeks=1)


def problem(capacity, items):
    return KnapsackInput(total_capacity=capacity, candidates=tuple(
        Candidate(product_id=pid, contribution=value, capacity_requirement=weight)
        for pid, value, weight in items
    ))


def explicit(*, status="provisional", reference=None, source_kind="ie2_supplied", items=None):
    values = problem(5, items if items is not None else ((1, 60, 1), (2, 100, 2), (3, 120, 3)))
    return ExplicitInputs(
        **values.model_dump(), mode="explicit", approval_status=status, approval_reference=reference,
        contribution_unit="test points", capacity_unit="test positions",
        provenance=Provenance(
            candidate_policy="Explicitly supplied test candidates",
            contribution=Source(kind=source_kind, description="Test submission"),
            capacity_requirement=Source(kind="ie2_supplied", description="Test position requirement"),
            total_capacity=Source(kind="ie2_supplied", description="Test position budget"),
        ),
    )


def test_ratio_greedy_can_lose_to_exact_knapsack():
    result = compare(problem(50, ((1, 60, 10), (2, 100, 20), (3, 120, 30))))
    assert result.greedy.selected_product_ids == (1, 2)
    assert result.greedy.objective_value == 160
    assert result.greedy.capacity_used == 30 and result.greedy.remaining_capacity == 20
    assert result.greedy.capacity_utilization == 0.6 and result.greedy.selected_count == 2
    assert result.dynamic_programming.selected_product_ids == (2, 3)
    assert result.dynamic_programming.objective_value == 220
    assert result.dynamic_programming.capacity_used == 50
    assert result.objective_difference == 60
    assert result.relative_objective_gap == pytest.approx(60 / 220)


def test_both_ties_are_deterministic_and_decimal_totals_are_exact():
    items = ((3, "999999999999.999999", 2), (2, "999999999999.999999", 2), (1, "0.000001", 1))
    for order in (items, reversed(items)):
        result = compare(problem(3, order))
        for algorithm in (result.greedy, result.dynamic_programming):
            assert algorithm.selected_product_ids == (1, 2)
            assert algorithm.objective_value == Decimal("1000000000000.000000")
        assert result.relative_objective_gap == 0


def test_exact_solver_matches_exhaustive_reference_for_tiny_cases():
    items = ((1, "1.250001", 3), (2, "2.5", 4), (3, "0.500001", 1),
             (4, "-7.1", 1), (5, 0, 1), (6, "2.0", 2))
    for capacity in range(10):
        inputs = problem(capacity, items)
        feasible = {
            tuple(sorted(item.product_id for item in chosen)): sum(item.contribution for item in chosen)
            for n in range(len(items) + 1)
            for chosen in combinations(inputs.candidates, n)
            if sum(item.capacity_requirement for item in chosen) <= capacity
        }
        result = compare(inputs)
        assert result.dynamic_programming.objective_value == max(feasible.values())
        assert result.dynamic_programming.objective_value >= result.greedy.objective_value
        for algorithm in (result.greedy, result.dynamic_programming):
            assert feasible[algorithm.selected_product_ids] == algorithm.objective_value
            assert algorithm.capacity_used <= capacity
            assert len(set(algorithm.selected_product_ids)) == algorithm.selected_count
            assert set(algorithm.selected_product_ids).isdisjoint({4, 5})


def test_empty_solution_and_undefined_ratios():
    for inputs in (problem(0, ((1, 1, 1),)), problem(4, ()), problem(2, ((1, 99, 3),))):
        result = compare(inputs)
        for algorithm in (result.greedy, result.dynamic_programming):
            assert algorithm.objective_value == 0 and algorithm.selected_product_ids == ()
            assert algorithm.capacity_utilization == (0.0 if inputs.total_capacity else None)
        assert result.objective_difference == 0 and result.relative_objective_gap is None


def test_rejects_invalid_capacity_and_resource_limit():
    for capacity in (-1, 1.5, 1.0, True, "3", 100_001):
        with pytest.raises(ValidationError, match="total_capacity"):
            problem(capacity, ())
    with pytest.raises(ValidationError, match="grid exceeds"):
        problem(100_000, ((i, 1, 1) for i in range(20)))


def test_rejects_duplicates_invalid_weights_and_inexact_contributions():
    with pytest.raises(ValidationError, match="Duplicate"):
        problem(5, ((1, 1, 2), (1, 2, 1)))
    for value in ("NaN", "Infinity", "-Infinity", "0.0000001", "1000000000000", 0.1, True, None):
        with pytest.raises(ValidationError, match="contribution"):
            problem(5, ((1, value, 1),))
    for weight in (0, -1, 1.5, "1", True):
        with pytest.raises(ValidationError, match="capacity_requirement"):
            problem(5, ((1, 1, weight),))
    with pytest.raises(ValidationError, match="contribution"):
        Candidate(product_id=1, capacity_requirement=1)
    assert str(problem(5, ((1, "0E-1000000", 1),)).candidates[0].contribution) == "0.000000"


def test_manifest_preserves_provisional_status_and_requires_an_approval_reference():
    assert explicit(source_kind="assumed").approval_status == "provisional"
    with pytest.raises(ValidationError, match="approval reference"):
        explicit(status="approved")
    with pytest.raises(ValidationError, match="provisional"):
        explicit(status="approved", reference="Test review", source_kind="assumed")
    approved = explicit(status="approved", reference="Test review", items=((1, "1.123456", 1),))
    assert MANIFEST.validate_json(approved.model_dump_json()).candidates[0].contribution == Decimal("1.123456")


@pytest.fixture
def stored_forecast(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'assortment.sqlite'}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    products = [
        dict(product_id=pid, name=f"Product {pid}", category="Test", manufacturer="Test")
        for pid in range(1, 8)
    ]
    visits = [
        dict(visit_id=visit_id, pos_id=9561, visited_at=datetime.combine(day, datetime.min.time()),
             elapsed_days=0, reported_sellouts=0, reported_units_sold=0, reported_revenue=0)
        for visit_id, day in ((1, ANCHOR - WEEK), (2, ANCHOR))
    ]
    slots = [
        dict(visit_id=visit_id, slot_id=f"T1-C{column}", product_id=pid, tray_number=1, column_number=column,
             capacity=10, par_level=10, arrival_stock=1, counted_arrival_stock=1, units_added=0,
             units_removed=0, units_spoiled=0, ending_stock=1, units_sold=0, unit_price=1, unit_cost=1,
             empty_on_arrival=False, product_changed=False, quality_flags=None)
        for visit_id, pids in ((1, (7,)), (2, (1, 1, 2, 3, 4, 5, 6)))
        for column, pid in enumerate(pids, 1)
    ]
    weekly = [
        dict(product_id=pid, week_start=ANCHOR, units_sold=0, revenue=0, gross_profit=0, units_spoiled=0,
             slot_observations=1, empty_on_arrival_count=0, distinct_slots=1, average_slot_capacity=10,
             average_unit_price=1)
        for pid in range(1, 7)
    ]
    dataset = Dataset(products, visits, slots, weekly, {}, {})
    load_dataset(engine, dataset)
    run_id = uuid4()
    with engine.begin() as connection:
        connection.execute(ForecastRun.__table__.insert(), dict(
            run_id=run_id, created_at=datetime.now(timezone.utc), anchor_week=ANCHOR,
            horizon_weeks=2, holdout_weeks=8, settings={},
        ))
        connection.execute(ForecastProduct.__table__.insert(), [
            dict(run_id=run_id, product_id=pid, present_at_final_visit=True, observed_weeks=20,
                 usable_weeks=20, zero_sales_weeks=0, input_sha256="0" * 64, preferred_model=preferred,
                 comparison_reason=reason)
            for pid, preferred, reason in (
                (1, "holt_winters", "lower_mase"), (2, "holt_winters", "lower_mase"),
                (3, None, "insufficient_history"), (5, "holt_winters", "lower_mase"), (6, None, "model_failed"),
            )
        ])
        connection.execute(ForecastModel.__table__.insert(), [
            dict(run_id=run_id, product_id=pid, model=model, evaluation_status="ok",
                 future_status=status, future_reason=reason)
            for pid, model, status, reason in (
                (1, "holt_winters", "ok", None), (2, "holt_winters", "failed", "did_not_converge"),
                (2, "gradient_boosting", "ok", None), (5, "holt_winters", "ok", None),
            )
        ])
        connection.execute(ForecastValue.__table__.insert(), [
            dict(run_id=run_id, product_id=pid, model=model, kind="future",
                 week_start=ANCHOR + i * WEEK, predicted_units=value)
            for pid, model, values in (
                (1, "holt_winters", (1.1, 2.2)), (2, "gradient_boosting", (99, 99)),
                (5, "holt_winters", (1,)),
            )
            for i, value in enumerate(values, 1)
        ])
    yield engine, dataset, run_id
    engine.dispose()


def test_demo_excludes_unavailable_forecasts_and_persists_reproducible_inputs(stored_forecast):
    engine, _, source = stored_forecast
    run = run_optimization(engine, ForecastDemoInputs(mode="forecast_demo", total_capacity=2), forecast_run_id=source)
    assert run.approval_status == "provisional"
    assert run.source_forecast_run.run_id == source and run.source_visit_id == 2
    assert run.provenance.contribution.kind == "model_generated"
    assert run.provenance.total_capacity.kind == "assumed"
    assert [(item.product_id, item.reason, item.detail) for item in run.exclusions] == [
        (2, "preferred_future_unavailable", "did_not_converge"),
        (3, "no_preferred_model", "insufficient_history"),
        (4, "missing_forecast_product", None),
        (5, "incomplete_preferred_future_series", None),
        (6, "no_preferred_model", "model_failed"),
    ]
    with Session(engine) as session:
        saved = run_detail(session, run.run_id)
        assert saved == run
    [candidate] = saved.candidates
    assert (candidate.product_id, candidate.contribution, candidate.capacity_requirement, candidate.forecast_model) == (
        1, Decimal("3.300000"), 2, "holt_winters",
    )
    replay = compare(KnapsackInput(total_capacity=saved.total_capacity, candidates=tuple(saved.candidates)))
    for stored, calculated in zip(saved.results, (replay.greedy, replay.dynamic_programming), strict=True):
        assert stored.objective_value == calculated.objective_value
        assert stored.selected_product_ids == list(calculated.selected_product_ids)
        assert stored.capacity_used == calculated.capacity_used


def test_explicit_run_survives_reload_and_blocks_removing_referenced_catalog_id(stored_forecast):
    engine, dataset, _ = stored_forecast
    run = run_optimization(engine, explicit(status="approved", reference="Test review", items=((7, 7, 2),)))
    assert run.approval_status == "approved" and run.approval_reference == "Test review"
    assert run.source_forecast_run is None and run.candidates[0].product_name == "Product 7"
    renamed = [dict(item, name="Renamed") if item["product_id"] == 7 else item for item in dataset.products]
    load_dataset(engine, replace(dataset, products=renamed))
    with pytest.raises(IntegrityError):
        load_dataset(engine, replace(dataset, products=dataset.products[:-1], slot_visits=dataset.slot_visits[1:]))
    with Session(engine) as session:
        assert run_detail(session, run.run_id) == run
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(OptimizationSelection.__table__.insert(), dict(
            run_id=run.run_id, algorithm="greedy", product_id=1,
        ))


def test_bad_source_or_unknown_candidates_leave_no_saved_run(stored_forecast):
    engine, _, source = stored_forecast
    with pytest.raises(OptimizationInputError, match="Unknown catalog"):
        run_optimization(engine, explicit(items=((1000, 1, 1),)))
    with pytest.raises(OptimizationInputError, match="does not exist"):
        run_optimization(engine, explicit(), forecast_run_id=uuid4())
    with pytest.raises(OptimizationInputError, match="--forecast-run"):
        run_optimization(engine, ForecastDemoInputs(mode="forecast_demo", total_capacity=2))
    with pytest.raises(OptimizationInputError, match="Model-generated"):
        run_optimization(engine, explicit(source_kind="model_generated"))
    with Session(engine) as session, session.begin():
        session.get(ForecastRun, source).anchor_week -= WEEK
    with pytest.raises(OptimizationInputError, match="latest reporting week"):
        run_optimization(
            engine, ForecastDemoInputs(mode="forecast_demo", total_capacity=2), forecast_run_id=source,
        )
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(OptimizationRun)) == 0


def test_run_api_paginates_and_exposes_results_status_and_validation_errors(stored_forecast):
    engine, _, _ = stored_forecast
    old = run_optimization(engine, explicit(status="approved", reference="Test review"))
    new = run_optimization(engine, explicit(source_kind="assumed"))
    # Sequential calls can share a clock tick on Windows. This test exercises the timestamp ordering.
    with Session(engine) as db, db.begin():
        old_record = db.get(OptimizationRun, old.run_id)
        new_record = db.get(OptimizationRun, new.run_id)
        old_record.created_at = new_record.created_at - WEEK

    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app) as client:
            path = "/api/v1/optimization/runs"
            response = client.get(path, params={"page_size": 1})
            assert response.status_code == 200
            data = response.json()
            assert data["total"] == 2 and data["items"][0]["run_id"] == str(new.run_id)
            assert data["items"][0]["approval_status"] == "provisional"
            assert client.get(path, params={"page_size": 1, "page": 2}).json()["items"][0]["run_id"] == str(old.run_id)
            response = client.get(f"{path}/{old.run_id}")
            assert response.status_code == 200
            detail = response.json()
            assert detail["approval_status"] == "approved" and detail["approval_reference"] == "Test review"
            greedy, exact = detail["results"]
            assert greedy["selected_product_ids"] == [1, 2] and greedy["objective_value"] == "160.000000"
            assert exact["selected_product_ids"] == [2, 3] and exact["capacity_used"] == 5
            assert Decimal(detail["objective_difference"]) == 60 and len(detail["candidates"]) == 3
            assert client.get(f"{path}/{uuid4()}").status_code == 404
            assert client.get(f"{path}/bad-id").status_code == 422
            assert client.get(path, params={"page_size": 101}).status_code == 422
    finally:
        app.dependency_overrides.pop(get_session)
