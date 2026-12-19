"""Append the historical IE-1 experiment and the phase-specific planning handoff."""

import argparse
import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, time, timezone
from decimal import Decimal
from hashlib import sha256
from importlib.metadata import version
from math import isfinite
from platform import python_version
from statistics import mean, median
from uuid import uuid4

import numpy as np
from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DatabaseConfigurationError
from app.db.session import get_engine
from app.forecasting import ForecastFitError, WEEK
from app.models.historical_forecast import Report4Evaluation, Report4Metric, Report4PlanningValue, Report4Product, Report4Run
from app.models.retail import Product, SlotVisit, Visit, WeeklyProductSale
from app.services.workbook import POS_ID
from app.historical_forecasting import (
    HOLT_MAXFUN, HOLT_OPTIMIZER, LIGHTGBM_OPTIONS, MODELS, PROTOCOL, cohort, evaluate, fit_holt, holt_variant,
)
from app.forecast_features import (
    ABC_THRESHOLDS, HORIZONS, INTERMITTENT_THRESHOLD, MIN_HISTORY, SEASONAL_HISTORY, TEST_WEEKS,
    WeeklyObservation, continuous_history,
)

logger = logging.getLogger(__name__)
PLANNING_INPUT_WEEKS = 8
RESIDUAL_LIMIT = 52
RESIDUAL_DDOF = 0


class Report4RunError(ValueError):
    pass


def canonical_inputs(connection):
    names = dict(connection.execute(
        select(Product.product_id, Product.name).order_by(Product.product_id)
    ).all())
    sales = connection.execute(select(
        WeeklyProductSale.product_id, WeeklyProductSale.week_start, WeeklyProductSale.units_sold,
        WeeklyProductSale.average_unit_price, WeeklyProductSale.revenue, WeeklyProductSale.empty_on_arrival_count,
    ).order_by(WeeklyProductSale.product_id, WeeklyProductSale.week_start)).all()
    slots = connection.execute(select(
        Visit.pos_id, Visit.visit_id, Visit.visited_at, SlotVisit.slot_id, SlotVisit.product_id,
        SlotVisit.capacity, SlotVisit.unit_price, SlotVisit.unit_cost, SlotVisit.empty_on_arrival, SlotVisit.units_sold,
    ).join(SlotVisit, SlotVisit.visit_id == Visit.visit_id).order_by(
        Visit.visited_at, Visit.visit_id, SlotVisit.slot_id
    )).all()
    if not sales or {row.pos_id for row in slots} != {POS_ID}:
        raise Report4RunError(f"Load the canonical machine {POS_ID} dataset before running Report 4")
    if any(row.week_start.weekday() != 0 for row in sales):
        raise Report4RunError("Report 4 requires Monday reporting weeks")
    catalog = {pid: {} for pid in names}
    for pid, week, units, price, revenue, empty_count in sales:
        catalog[pid][week] = WeeklyObservation(units, price, revenue, empty_count > 0)
    fingerprint = sha256(json.dumps(
        [list(names.items()), [tuple(row) for row in sales], [tuple(row) for row in slots]],
        default=str, separators=(",", ":"),
    ).encode()).hexdigest()
    return names, catalog, slots, sales, fingerprint


def planning_window(slots, cutoff: datetime):
    start = cutoff - WEEK * PLANNING_INPUT_WEEKS
    pre = [row for row in slots if start <= row.visited_at < cutoff]
    if not pre:
        raise Report4RunError("No source slots in the eight weeks before the planning cutoff")
    last = max(pre, key=lambda row: (row.visited_at, row.visit_id))
    observed = Counter(row.product_id for row in pre if row.visit_id == last.visit_id)
    by_product = defaultdict(list)
    for row in pre:
        by_product[row.product_id].append(row)
    return last, observed, by_product, len({row.visit_id for row in pre}) / PLANNING_INPUT_WEEKS


def planning_result(series, origin, targets, recent, observed_slots: int | None):
    result = dict(
        planning_status="not_candidate", planning_reason="not_at_pretest_visit", requested_method=None,
        actual_method=None, forecast_week=None, forecast_total=None, sigma_week=None, residual_count=None,
        slots_observed=observed_slots, slot_capacity=None, unit_price=None, unit_cost=None, unit_margin=None,
        slot_observations_pre8=None, empty_slot_observations_pre8=None,
    )
    if observed_slots is None:
        return result, []
    price = median(row.unit_price for row in recent)
    cost = median(row.unit_cost for row in recent)
    result.update(
        slot_capacity=Decimal(median(row.capacity for row in recent)),
        unit_price=price, unit_cost=cost, unit_margin=price - cost,
        slot_observations_pre8=len(recent), empty_slot_observations_pre8=sum(row.empty_on_arrival for row in recent),
    )
    units = [row.units for row in continuous_history(series, origin)]
    if len(units) < 2:
        result.update(planning_status="ineligible", planning_reason="insufficient_origin_history")
        return result, []
    variant = holt_variant(len(units))
    result["requested_method"] = variant
    try:
        predictions, residuals = fit_holt(units, len(targets))
        recent_residuals = residuals[-RESIDUAL_LIMIT:]
        sigma = float(np.std(recent_residuals, ddof=RESIDUAL_DDOF))
        if not isfinite(sigma):
            raise ForecastFitError("invalid_residuals")
    except ForecastFitError as exc:
        result.update(planning_status="failed", planning_reason=str(exc))
        return result, []
    result.update(
        planning_status="ok", planning_reason=None, actual_method=variant, forecast_week=mean(predictions),
        forecast_total=sum(predictions), sigma_week=sigma, residual_count=len(recent_residuals),
    )
    return result, [dict(target_week=target, predicted_units=value)
                    for target, value in zip(targets, predictions, strict=True)]


def operator_baseline(slots, start: datetime) -> dict:
    def summarize(rows):
        return dict(
            visits=len({row.visit_id for row in rows}), units_sold=sum(row.units_sold for row in rows),
            gross_profit=str(sum((row.units_sold * (row.unit_price - row.unit_cost) for row in rows), Decimal(0))),
            slot_observations=len(rows), empty_slot_observations=sum(row.empty_on_arrival for row in rows),
        )
    return {
        "previous_13_weeks": summarize([row for row in slots if start - WEEK * TEST_WEEKS <= row.visited_at < start]),
        "evaluation_period": summarize([row for row in slots if start <= row.visited_at < start + WEEK * TEST_WEEKS]),
    }


def run_report4(engine: Engine) -> dict:
    run_id = uuid4()
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            connection.execute(text("LOCK TABLE products IN SHARE MODE"))
        names, catalog, slots, sales, fingerprint = canonical_inputs(connection)
        end = max(row.week_start for row in sales)
        targets = [end - WEEK * offset for offset in reversed(range(TEST_WEEKS))]
        origin = targets[0] - WEEK
        cutoff = datetime.combine(targets[0], time.min)
        last, candidate_slots, recent, visit_rate = planning_window(slots, cutoff)
        products = cohort(catalog, targets, set(candidate_slots))
        points, metrics, coverage = evaluate(catalog, products, targets)
        values = []
        for pid, product in products.items():
            planning, predictions = planning_result(catalog[pid], origin, targets, recent[pid], candidate_slots.get(pid))
            product.update(planning, product_id=pid, product_name=names[pid])
            values.extend(dict(point, product_id=pid) for point in predictions)
        coverage["planning_statuses"] = dict(Counter(row["planning_status"] for row in products.values()))
        configuration = {
            "source": "canonical_9561_weekly_product_sales_and_slot_visits",
            "source_date_convention": "calendar_monday_observations_through_origin_week",
            "models": list(MODELS), "horizons": list(HORIZONS), "lightgbm": LIGHTGBM_OPTIONS,
            "minimum_evaluation_training_weeks": MIN_HISTORY,
            "minimum_seasonal_history_weeks": SEASONAL_HISTORY,
            "holt": {"trend": "add", "damped_trend": True, "initialization_method": "estimated",
                     "seasonal": "add", "seasonal_periods": 52,
                     "optimizer": HOLT_OPTIMIZER, "optimizer_maxfun": HOLT_MAXFUN},
            "price_feature": "last_known_weekly_average_price_at_origin",
            "abc_thresholds": [str(value) for value in ABC_THRESHOLDS],
            "abc_ties": "ascending_product_id", "abc_training_cutoff": origin.isoformat(),
            "abc_retrospective_cutoff": end.isoformat(), "intermittent_threshold": INTERMITTENT_THRESHOLD,
            "planning_input_weeks": PLANNING_INPUT_WEEKS, "residual_limit": RESIDUAL_LIMIT,
            "residual_ddof": RESIDUAL_DDOF, "currency": None,
            "python": python_version(),
            "libraries": {name: version(name) for name in ("numpy", "pandas", "scipy", "statsmodels", "lightgbm", "scikit-learn")},
        }
        connection.execute(Report4Run.__table__.insert(), dict(
            run_id=run_id, created_at=datetime.now(timezone.utc), protocol=PROTOCOL, pos_id=last.pos_id,
            evaluation_start=targets[0], evaluation_end=end, planning_origin=origin, planning_horizon=TEST_WEEKS,
            planning_visit_id=last.visit_id, planning_visited_at=last.visited_at,
            planned_visits_per_week=visit_rate, observed_slot_count=sum(candidate_slots.values()),
            canonical_sha256=fingerprint, settings=configuration, coverage=coverage,
            operator_baseline=operator_baseline(slots, cutoff),
        ))
        for table, rows in (
            (Report4Product, products.values()), (Report4Evaluation, points),
            (Report4Metric, metrics), (Report4PlanningValue, values),
        ):
            records = [dict(row, run_id=run_id) for row in rows]
            if records:
                connection.execute(table.__table__.insert(), records)
    return dict(run_id=str(run_id), protocol=PROTOCOL, evaluation_points=len(points),
                planning_values=len(values), metric_rows=len(metrics), coverage=coverage)


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        result = run_report4(get_engine())
    except (Report4RunError, DatabaseConfigurationError) as exc:
        logger.error("%s", exc)
        return 1
    except SQLAlchemyError as exc:
        logger.error("Report 4 could not be saved (%s). Check the connection and migrations.", type(exc).__name__)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
