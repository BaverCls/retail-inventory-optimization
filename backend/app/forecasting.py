"""Numerical forecasting and fixed-origin evaluation for weekly sales."""

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from math import isclose, isfinite
from statistics import fmean

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.holtwinters import ExponentialSmoothing

WEEK = timedelta(weeks=1)
HOLDOUT_WEEKS = 8
MIN_TRAINING_WEEKS = 16
DEFAULT_HORIZON = 4
MAX_HORIZON = 52
SEASON_WEEKS = 52
LAGS = (1, 2, 4)
ROLLING_WEEKS = 4
MODELS = ("holt_winters", "gradient_boosting")
BOOSTING_OPTIONS = {
    "loss": "squared_error",
    "n_estimators": 80,
    "max_depth": 2,
    "learning_rate": 0.05,
    "min_samples_leaf": 3,
    "random_state": 42,
}


@dataclass(frozen=True)
class Observation:
    week: date
    units: int


@dataclass(frozen=True)
class Metrics:
    mape: float | None
    mase: float | None


class ForecastFitError(RuntimeError):
    """The estimator could not produce a usable forecast."""


def contiguous_tail(observations: Sequence[Observation]) -> Sequence[Observation]:
    """Use the latest uninterrupted block of the ordered, observed series."""
    for index in range(len(observations) - 1, 0, -1):
        if observations[index].week - observations[index - 1].week != WEEK:
            return observations[index:]
    return observations


def evaluation_split(observations: Sequence[Observation]):
    if len(observations) < MIN_TRAINING_WEEKS + HOLDOUT_WEEKS:
        return None
    return observations[:-HOLDOUT_WEEKS], observations[-HOLDOUT_WEEKS:]


def naive_scale(training: Sequence[int]) -> float:
    """In-sample MAE of a one-week, nonseasonal naive prediction."""
    return fmean(abs(right - left) for left, right in zip(training, training[1:]))


def evaluate(actual: Sequence[int], predicted: Sequence[float], scale: float) -> Metrics:
    errors = [(observed, abs(observed - estimate))
              for observed, estimate in zip(actual, predicted, strict=True)]
    percentage_errors = [error / observed for observed, error in errors if observed > 0]
    return Metrics(
        mape=100 * fmean(percentage_errors) if percentage_errors else None,
        mase=fmean(error for _, error in errors) / scale if scale > 0 else None,
    )


def compare(results: dict[str, Metrics]) -> tuple[str | None, str]:
    if not all(model in results for model in MODELS):
        return None, "model_failed"
    first, second = (results[model] for model in MODELS)
    mase_comparable = first.mase is not None and second.mase is not None
    if mase_comparable and not isclose(first.mase, second.mase, rel_tol=1e-9, abs_tol=1e-9):
        return (MODELS[0] if first.mase < second.mase else MODELS[1]), "lower_mase"
    if first.mape is not None and second.mape is not None:
        if not isclose(first.mape, second.mape, rel_tol=1e-9, abs_tol=1e-9):
            return (
                MODELS[0] if first.mape < second.mape else MODELS[1],
                "lower_mape_tiebreak" if mase_comparable else "lower_mape_only",
            )
        return None, "metrics_tied"
    return None, "metrics_tied" if mase_comparable else "no_comparable_metrics"


def model_settings(model: str, observations: int) -> dict:
    if model == "holt_winters":
        seasonal = observations >= 2 * SEASON_WEEKS
        return {
            "trend": "add",
            "damped_trend": True,
            "seasonal": "add" if seasonal else None,
            "seasonal_periods": SEASON_WEEKS if seasonal else None,
            "initialization_method": "estimated",
            "use_boxcox": False,
        }
    if model == "gradient_boosting":
        return {"estimator": dict(BOOSTING_OPTIONS), "lags": list(LAGS), "rolling_weeks": ROLLING_WEEKS}
    raise ValueError("Unknown forecast model")


def lag_features(prior: Sequence[float], settings: dict) -> list[float]:
    return [
        *(prior[-lag] for lag in settings["lags"]),
        fmean(prior[-settings["rolling_weeks"]:]),
    ]


def boosting_training_rows(history: Sequence[float], settings: dict):
    lookback = max(*settings["lags"], settings["rolling_weeks"])
    features = [lag_features(history[:index], settings) for index in range(lookback, len(history))]
    return features, history[lookback:]


def predict(model: str, history: Sequence[int], horizon: int, settings: dict) -> list[float]:
    try:
        if model == "holt_winters":
            with warnings.catch_warnings():
                warnings.filterwarnings("error", category=ConvergenceWarning)
                # Constant series can have exact fits and a log(0) information criterion.
                warnings.filterwarnings("ignore", "divide by zero encountered in log", RuntimeWarning)
                fit = ExponentialSmoothing(np.asarray(history, dtype=float), **settings).fit()
                estimates = fit.forecast(horizon)
        elif model == "gradient_boosting":
            features, targets = boosting_training_rows(history, settings)
            fit = GradientBoostingRegressor(**settings["estimator"]).fit(features, targets)
            prior = list(history)
            estimates = []
            for _ in range(horizon):
                estimate = float(fit.predict([lag_features(prior, settings)])[0])
                estimates.append(estimate)
                prior.append(max(estimate, 0.0))
        else:
            raise ValueError("Unknown forecast model")
    except ConvergenceWarning as exc:
        raise ForecastFitError("did_not_converge") from exc
    except (ValueError, ArithmeticError, np.linalg.LinAlgError, RuntimeError) as exc:
        raise ForecastFitError("fit_or_prediction_error") from exc
    if len(estimates) != horizon or not all(isfinite(value) for value in estimates):
        raise ForecastFitError("invalid_predictions")
    return [max(float(value), 0.0) for value in estimates]
