"""Rolling-origin and fixed-origin forecasting under the IE-1 Report 4 protocol."""

import warnings
from collections import Counter
from datetime import date
from math import isfinite
from statistics import mean

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from lightgbm.basic import LightGBMError
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from app.forecasting import ForecastFitError, SEASON_WEEKS, WEEK
from app.forecast_features import (
    HORIZONS, INTERMITTENT_THRESHOLD, MIN_HISTORY, SEASONAL_HISTORY, TEST_WEEKS,
    DirectFeatures, Series, abc_classes, continuous_history,
)
from app.forecast_metrics import initial_scale, metric_rows

PROTOCOL = "report4-rolling-origin-v1"
MODELS = ("naive", "seasonal_naive", "holt_winters", "lightgbm")
HOLT_OPTIMIZER = "L-BFGS-B"
HOLT_MAXFUN = 60_000
LIGHTGBM_OPTIONS = {
    "n_estimators": 300, "learning_rate": 0.05, "num_leaves": 15, "min_child_samples": 20,
    "subsample": 0.8, "subsample_freq": 1, "colsample_bytree": 0.8, "random_state": 42,
    "verbosity": -1, "n_jobs": 2,
}


def holt_variant(length: int) -> str:
    return "seasonal_holt_winters" if length >= SEASONAL_HISTORY else "damped_holt"


def nonnegative(estimates, horizon: int) -> list[float]:
    if len(estimates) != horizon or any(not isfinite(value) for value in estimates):
        raise ForecastFitError("invalid_predictions")
    return [max(float(value), 0.0) for value in estimates]


def fit_holt(units: list[int], horizon: int) -> tuple[list[float], np.ndarray]:
    settings = dict(trend="add", damped_trend=True, initialization_method="estimated")
    if holt_variant(len(units)) == "seasonal_holt_winters":
        settings.update(seasonal="add", seasonal_periods=SEASON_WEEKS)
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("error", category=ConvergenceWarning)
            # An exact fit can have a log(0) information criterion.
            warnings.filterwarnings("ignore", "divide by zero encountered in log", RuntimeWarning)
            fit = ExponentialSmoothing(np.asarray(units, dtype=float), **settings).fit(
                method=HOLT_OPTIMIZER, minimize_kwargs={"options": {"maxfun": HOLT_MAXFUN}},
            )
            if fit.mle_retvals is None or not fit.mle_retvals.success:
                raise ForecastFitError("did_not_converge")
            if not isfinite(fit.sse):
                raise ForecastFitError("numerical_fit_error")
            predictions = nonnegative(fit.forecast(horizon), horizon)
            residuals = np.asarray(fit.resid)
            if residuals.shape != (len(units),) or not np.isfinite(residuals).all():
                raise ForecastFitError("invalid_residuals")
            return predictions, residuals
    except ConvergenceWarning as exc:
        raise ForecastFitError("did_not_converge") from exc
    except ForecastFitError:
        raise
    except (ArithmeticError, np.linalg.LinAlgError) as exc:
        raise ForecastFitError("numerical_fit_error") from exc
    except (ValueError, RuntimeError) as exc:
        raise ForecastFitError("fit_or_prediction_error") from exc


def training_rows(features: dict[int, DirectFeatures], origin: date, horizon: int) -> pd.DataFrame:
    rows = []
    for pid, panel in sorted(features.items()):
        for target, observation in sorted(panel.series.items()):
            if target > origin:
                break
            values = panel.at(target, horizon)
            if values[f"lag{horizon}"] is not None:
                rows.append(dict(values, product_id=pid, label=observation.units))
    return pd.DataFrame(rows)


def pooled_predictions(
    features: dict[int, DirectFeatures], pids: list[int], target: date, horizon: int,
) -> dict[int, float | ForecastFitError]:
    if not pids:
        return {}
    training = training_rows(features, target - WEEK * horizon, horizon)
    if training.empty:
        return dict.fromkeys(pids, ForecastFitError("insufficient_pooled_training"))
    categories = sorted(training.product_id.unique())
    training["product_id"] = pd.Categorical(training.product_id, categories=categories)
    prediction = pd.DataFrame([
        dict(features[pid].at(target, horizon), product_id=pid) for pid in pids
    ])
    prediction["product_id"] = pd.Categorical(prediction.product_id, categories=categories)
    columns = training.columns.drop("label")
    # An entirely unknown numeric feature is represented as missing, with a numeric dtype.
    numeric = columns.drop("product_id")
    training = training.astype(dict.fromkeys(numeric, "float64"))
    prediction = prediction.astype(dict.fromkeys(numeric, "float64"))
    try:
        model = LGBMRegressor(**LIGHTGBM_OPTIONS)
        model.fit(training[columns], training.label, categorical_feature=["product_id"])
        estimates = model.predict(prediction[columns])
    except (LightGBMError, ValueError, ArithmeticError, RuntimeError):
        return dict.fromkeys(pids, ForecastFitError("fit_or_prediction_error"))
    return {
        pid: max(float(value), 0.0) if isfinite(value) else ForecastFitError("invalid_predictions")
        for pid, value in zip(pids, estimates, strict=True)
    }


def cohort(
    catalog: dict[int, Series], targets: list[date], planning_candidates: set[int],
) -> dict[int, dict]:
    origin = targets[0] - WEEK
    full_abc = abc_classes(catalog, targets[-1])
    training_abc = abc_classes(catalog, origin)
    result = {}
    for pid, series in sorted(catalog.items()):
        history = continuous_history(series, origin)
        candidate = pid in planning_candidates
        complete = all(target in series for target in targets)
        if not candidate:
            reason = "not_at_pretest_visit"
        elif len(history) < MIN_HISTORY:
            reason = "insufficient_initial_history"
        elif not complete:
            reason = "incomplete_test_observations"
        else:
            reason = None
        zero_share = mean(row.units == 0 for row in history) if history else None
        result[pid] = dict(
            planning_candidate=candidate, evaluation_eligible=reason is None, exclusion_reason=reason,
            first_observed_week=min(series, default=None), last_observed_week=max(series, default=None),
            initial_training_weeks=len(history), observed_test_weeks=sum(target in series for target in targets),
            abc_retrospective=full_abc.get(pid), abc_training=training_abc.get(pid),
            zero_share_train=zero_share, intermittent=zero_share > INTERMITTENT_THRESHOLD if zero_share is not None else None,
            mase_scale=initial_scale([row.units for row in history]),
            stockout_flagged_training_week_share=mean(row.stockout_flagged for row in history) if history else None,
        )
    return result


def baseline_predictions(series: Series, target: date, history: list[int]) -> tuple[float, float, bool]:
    annual = series.get(target - WEEK * SEASON_WEEKS)
    return float(history[-1]), float(annual.units if annual is not None else history[-1]), annual is None


def evaluation_points(catalog: dict[int, Series], products: dict[int, dict], targets: list[date]) -> list[dict]:
    features = {pid: DirectFeatures(series) for pid, series in catalog.items()}
    points = []
    for horizon in HORIZONS:
        for target in targets:
            origin = target - WEEK * horizon
            histories = {
                pid: [row.units for row in continuous_history(catalog[pid], origin)]
                for pid, product in products.items() if product["evaluation_eligible"]
            }
            pooled = pooled_predictions(features, [pid for pid, history in histories.items()
                                                   if len(history) >= MIN_HISTORY], target, horizon)
            for pid, history in histories.items():
                observation = catalog[pid][target]
                variant = holt_variant(len(history)) if len(history) >= MIN_HISTORY else None
                common = dict(
                    product_id=pid, horizon=horizon, origin_week=origin, target_week=target,
                    actual_units=observation.units, stockout_flagged=observation.stockout_flagged,
                    training_weeks=len(history), holt_variant=variant,
                )
                if variant is None:
                    points.extend(dict(common, model=model, actual_method=None, status="ineligible",
                                       reason="insufficient_origin_history", predicted_units=None) for model in MODELS)
                    continue
                naive, seasonal, fallback = baseline_predictions(catalog[pid], target, history)
                points.append(dict(common, model="naive", actual_method="naive", status="ok",
                                   reason=None, predicted_units=naive))
                points.append(dict(
                    common, model="seasonal_naive", actual_method="naive" if fallback else "seasonal_naive",
                    status="fallback" if fallback else "ok", reason="annual_observation_missing" if fallback else None,
                    predicted_units=seasonal,
                ))
                try:
                    holt = fit_holt(history, horizon)[0][-1]
                except ForecastFitError as exc:
                    holt = exc
                for model, actual, outcome in (("holt_winters", variant, holt), ("lightgbm", "lightgbm", pooled[pid])):
                    failed = isinstance(outcome, ForecastFitError)
                    points.append(dict(
                        common, model=model, actual_method=None if failed else actual,
                        status="failed" if failed else "ok", reason=str(outcome) if failed else None,
                        predicted_units=None if failed else outcome,
                    ))
    return points


def evaluate(catalog: dict[int, Series], products: dict[int, dict], targets: list[date]) -> tuple[list, list, dict]:
    points = evaluation_points(catalog, products, targets)
    metrics = metric_rows(points, products)
    coverage = {}
    for horizon in HORIZONS:
        observations = [row for row in points if row["horizon"] == horizon and row["model"] == "naive"]
        coverage[str(horizon)] = dict(
            product_weeks=len(observations),
            positive_actual_weeks=sum(row["actual_units"] > 0 for row in observations),
            stockout_flagged_weeks=sum(row["stockout_flagged"] for row in observations),
            origin_ineligible_weeks=sum(row["status"] == "ineligible" for row in observations),
        )
    return points, metrics, dict(
        evaluation_products=sum(row["evaluation_eligible"] for row in products.values()),
        planning_candidates=sum(row["planning_candidate"] for row in products.values()),
        exclusions=dict(Counter(row["exclusion_reason"] for row in products.values() if row["exclusion_reason"])),
        horizons=coverage,
    )
