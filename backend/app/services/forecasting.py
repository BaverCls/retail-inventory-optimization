"""Fit and persist a reproducible weekly forecast run from the canonical database."""

import argparse
import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from platform import python_version
from uuid import uuid4

from sqlalchemy import func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DatabaseConfigurationError
from app.db.session import get_engine
from app.forecasting import (
    DEFAULT_HORIZON,
    HOLDOUT_WEEKS,
    MAX_HORIZON,
    MIN_TRAINING_WEEKS,
    MODELS,
    WEEK,
    ForecastFitError,
    Observation,
    compare,
    contiguous_tail,
    evaluate,
    evaluation_split,
    model_settings,
    naive_scale,
    predict,
)
from app.models.forecast import ForecastModel, ForecastProduct, ForecastRun, ForecastValue
from app.models.retail import Product, SlotVisit, Visit, WeeklyProductSale

logger = logging.getLogger(__name__)


class ForecastRunError(ValueError):
    """Canonical input is unavailable or the run request is invalid."""


def source_series(connection, product_id):
    products = select(Product.product_id).order_by(Product.product_id)
    if product_id is not None:
        products = products.where(Product.product_id == product_id)
    product_ids = connection.scalars(products).all()
    if not product_ids:
        raise ForecastRunError("Product not found" if product_id is not None else "The catalog is empty")

    latest_visit = connection.scalar(
        select(Visit.visit_id).order_by(Visit.visited_at.desc(), Visit.visit_id.desc()).limit(1)
    )
    anchor = connection.scalar(select(func.max(WeeklyProductSale.week_start)))
    if latest_visit is None or anchor is None:
        raise ForecastRunError("Load the canonical sales dataset before forecasting")
    active = set(connection.scalars(
        select(SlotVisit.product_id).where(SlotVisit.visit_id == latest_visit).distinct()
    ))
    sales = (
        select(WeeklyProductSale.product_id, WeeklyProductSale.week_start, WeeklyProductSale.units_sold)
        .where(WeeklyProductSale.product_id.in_(product_ids))
        .order_by(WeeklyProductSale.product_id, WeeklyProductSale.week_start)
    )
    observations = defaultdict(list)
    for pid, week, units in connection.execute(sales):
        observations[pid].append(Observation(week, units))
    return product_ids, anchor, active, observations


def result_for_product(run_id, product_id, observations, active, anchor, horizon):
    window = contiguous_tail(observations)
    split = evaluation_split(window)
    train, test = split or ((), ())
    training_units = [row.units for row in train]
    scale = naive_scale(training_units) if split else None
    input_hash = sha256(json.dumps(
        [(row.week.isoformat(), row.units) for row in observations], separators=(",", ":")
    ).encode()).hexdigest()
    key = {"run_id": run_id, "product_id": product_id}
    product = dict(
        key,
        present_at_final_visit=active,
        observed_weeks=len(observations),
        usable_weeks=len(window),
        zero_sales_weeks=sum(row.units == 0 for row in observations),
        input_sha256=input_hash,
        window_start=window[0].week if window else None,
        window_end=window[-1].week if window else None,
        evaluation_train_end=train[-1].week if split else None,
        test_zero_weeks=sum(row.units == 0 for row in test) if split else None,
        mase_scale=scale,
        preferred_model=None,
        comparison_reason="insufficient_history" if observations else "no_observations",
    )

    models, values, metrics = [], [], {}
    for name in MODELS:
        model_key = dict(key, model=name)
        model = dict(
            model_key,
            evaluation_status="ineligible",
            evaluation_reason=product["comparison_reason"],
            evaluation_config=None,
            mape=None,
            mase=None,
            future_status="skipped",
            future_reason=product["comparison_reason"],
            future_config=None,
        )
        models.append(model)
        if not split:
            continue

        config = model_settings(name, len(train))
        model["evaluation_config"] = config
        try:
            test_predictions = predict(name, training_units, HOLDOUT_WEEKS, config)
        except ForecastFitError as exc:
            model.update(evaluation_status="failed", evaluation_reason=str(exc),
                         future_reason="evaluation_failed")
            continue
        score = evaluate([row.units for row in test], test_predictions, scale)
        metrics[name] = score
        model.update(evaluation_status="ok", evaluation_reason=None, mape=score.mape, mase=score.mase)
        values.extend(
            dict(model_key, kind="evaluation", week_start=row.week,
                 actual_units=row.units, predicted_units=prediction)
            for row, prediction in zip(test, test_predictions, strict=True)
        )

        if not active or window[-1].week != anchor:
            model["future_reason"] = "not_at_final_visit" if not active else "missing_anchor_week"
            continue

        config = model_settings(name, len(window))
        model["future_config"] = config
        try:
            predictions = predict(name, [row.units for row in window], horizon, config)
        except ForecastFitError as exc:
            model.update(future_status="failed", future_reason=str(exc))
            continue
        model.update(future_status="ok", future_reason=None)
        values.extend(
            dict(model_key, kind="future", week_start=anchor + WEEK * step,
                 actual_units=None, predicted_units=prediction)
            for step, prediction in enumerate(predictions, 1)
        )

    if split:
        product["preferred_model"], product["comparison_reason"] = compare(metrics)
    return product, models, values


def run_forecasts(engine: Engine, *, product_id: int | None = None, horizon: int = DEFAULT_HORIZON):
    if not 1 <= horizon <= MAX_HORIZON:
        raise ForecastRunError(f"Horizon must be between 1 and {MAX_HORIZON} weeks")
    run_id = uuid4()
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # Coordinate with the canonical importer's exclusive writer lock.
            connection.execute(text("LOCK TABLE products IN SHARE MODE"))
        products, anchor, active, observations = source_series(connection, product_id)
        settings = {
            "implementation": "weekly-v1",
            "minimum_training_weeks": MIN_TRAINING_WEEKS,
            "window": "latest_contiguous_observations",
            "backtest": "fixed_origin",
            "mape": "positive_actuals_only",
            "mase": "training_lag_1_naive_mae",
            "model_selection": "mase_then_mape",
            "python": python_version(),
            "libraries": {
                name: version(name) for name in ("numpy", "scipy", "scikit-learn", "statsmodels")
            },
        }
        connection.execute(ForecastRun.__table__.insert(), {
            "run_id": run_id, "created_at": datetime.now(timezone.utc), "anchor_week": anchor,
            "horizon_weeks": horizon, "holdout_weeks": HOLDOUT_WEEKS, "settings": settings,
        })
        product_rows, model_rows, value_rows = [], [], []
        for pid in products:
            product, models, values = result_for_product(
                run_id, pid, observations[pid], pid in active, anchor, horizon
            )
            product_rows.append(product)
            model_rows.extend(models)
            value_rows.extend(values)
        connection.execute(ForecastProduct.__table__.insert(), product_rows)
        connection.execute(ForecastModel.__table__.insert(), model_rows)
        if value_rows:
            connection.execute(ForecastValue.__table__.insert(), value_rows)

    return {
        "run_id": str(run_id),
        "products": len(product_rows),
        "products_with_preference": sum(row["preferred_model"] is not None for row in product_rows),
        "model_results": len(model_rows),
        "evaluation_statuses": dict(Counter(row["evaluation_status"] for row in model_rows)),
        "future_statuses": dict(Counter(row["future_status"] for row in model_rows)),
        "value_counts": dict(Counter(row["kind"] for row in value_rows)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product-id", type=int, help="Limit the run to one source product")
    parser.add_argument("--horizon", type=int, default=DEFAULT_HORIZON, help="Future horizon in weeks")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        result = run_forecasts(get_engine(), product_id=args.product_id, horizon=args.horizon)
    except (ForecastRunError, DatabaseConfigurationError) as exc:
        logger.error("%s", exc)
        return 1
    except SQLAlchemyError as exc:
        logger.error("Forecast run could not be saved (%s). Check the connection and migrations.",
                     type(exc).__name__)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
