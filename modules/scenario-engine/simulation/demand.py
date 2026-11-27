"""Daily demand model estimated from visit-level sales.

Model
-----
Daily first-choice demand of product i on a weekday is Negative Binomial with
mean ``lam`` and shape ``r`` (variance ``lam * (1 + lam / r)``). A weekend day
has mean ``w * lam`` with the same success probability, so demand summed over
an interval with weekday-equivalent exposure ``e = weekday_days + w *
weekend_days`` is NB(n = r * e, p = r / (r + lam)). The daily simulation draws
from the same model.

Estimation (two steps)
1. ``lam`` and ``r`` per product from intervals without weekend days.
2. One weekend factor ``w`` for all products from the intervals that contain
   weekend days, holding step-1 parameters fixed.

Stock-outs censor sales: when a product sold out before the visit, demand was
at least the units sold. Those intervals enter the likelihood as P(X >= x)
instead of P(X = x) (right-censored maximum likelihood).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, stats

MIN_SHAPE, MAX_SHAPE = 1e-2, 1e4


@dataclass(frozen=True)
class Fit:
    mean_daily: float  # weekday mean demand
    shape: float  # NB shape r per day (inf for Poisson)
    loglik: float
    converged: bool


def _nb_loglik(lam, r, x, e, cens) -> float:
    p = r / (r + lam)
    n = r * e
    ll = np.where(cens, stats.nbinom.logsf(x - 1, n, p), stats.nbinom.logpmf(x, n, p))
    return float(ll.sum())


def _poisson_loglik(lam, x, e, cens) -> float:
    mu = lam * e
    ll = np.where(cens, stats.poisson.logsf(x - 1, mu), stats.poisson.logpmf(x, mu))
    return float(ll.sum())


def fit_negative_binomial(units, exposure, censored) -> Fit:
    """Censored NB maximum likelihood for one product."""
    x, e, c = (np.asarray(a) for a in (units, exposure, censored))
    lam0 = max(x.sum() / e.sum(), 1e-3)
    dispersion = ((x - lam0 * e) ** 2).sum() / (lam0 * e).sum()
    r0 = np.clip(lam0 / (dispersion - 1), MIN_SHAPE, MAX_SHAPE) if dispersion > 1.05 else 100.0
    res = optimize.minimize(
        lambda t: -_nb_loglik(np.exp(t[0]), np.exp(t[1]), x, e, c),
        x0=np.log([lam0, r0]),
        method="L-BFGS-B",
        bounds=[(np.log(1e-4), np.log(1e3)), (np.log(MIN_SHAPE), np.log(MAX_SHAPE))],
    )
    lam, r = np.exp(res.x)
    return Fit(mean_daily=float(lam), shape=float(r), loglik=-float(res.fun), converged=bool(res.success))


def fit_poisson(units, exposure, censored) -> Fit:
    """Censored Poisson maximum likelihood for one product (comparison model)."""
    x, e, c = (np.asarray(a) for a in (units, exposure, censored))
    lam0 = max(x.sum() / e.sum(), 1e-3)
    res = optimize.minimize_scalar(
        lambda t: -_poisson_loglik(np.exp(t), x, e, c), bounds=(np.log(lam0) - 3, np.log(lam0) + 3), method="bounded"
    )
    return Fit(mean_daily=float(np.exp(res.x)), shape=float("inf"), loglik=-float(res.fun), converged=bool(res.success))


def fit_weekday_demand(product_intervals: pd.DataFrame, product_ids=None) -> pd.DataFrame:
    """Step 1: per-product NB and Poisson fits on intervals without weekend days."""
    df = product_intervals[product_intervals["weekend_days"] == 0]
    if product_ids is not None:
        df = df[df["product_id"].isin(list(product_ids))]
    rows = []
    for product_id, g in df.groupby("product_id"):
        x, e, c = g["units_sold"].to_numpy(), g["weekday_days"].to_numpy(), g["censored"].to_numpy()
        nb, po = fit_negative_binomial(x, e, c), fit_poisson(x, e, c)
        rows.append(
            {
                "product_id": product_id,
                "n_weekday_intervals": len(g),
                "n_weekday_censored": int(c.sum()),
                "naive_rate": x.sum() / e.sum(),  # sales per weekday, ignoring stock-outs
                "mean_daily": nb.mean_daily,
                "shape": nb.shape,
                "dispersion_index": 1 + nb.mean_daily / nb.shape,
                "poisson_rate": po.mean_daily,
                "aic_nb": 2 * 2 - 2 * nb.loglik,
                "aic_poisson": 2 * 1 - 2 * po.loglik,
                "converged": nb.converged and po.converged,
            }
        )
    out = pd.DataFrame(rows)
    out["preferred"] = np.where(out["aic_nb"] < out["aic_poisson"], "NegBin", "Poisson")
    return out


def estimate_weekend_factor(product_intervals: pd.DataFrame, weekday_params: pd.DataFrame) -> float:
    """Step 2: shared weekend factor from intervals that contain weekend days."""
    params = weekday_params.set_index("product_id")[["mean_daily", "shape"]]
    df = product_intervals[(product_intervals["weekend_days"] > 0) & product_intervals["product_id"].isin(params.index)]
    df = df.join(params, on="product_id")
    x, c = df["units_sold"].to_numpy(), df["censored"].to_numpy()
    lam, r = df["mean_daily"].to_numpy(), df["shape"].to_numpy()
    wd, we = df["weekday_days"].to_numpy(), df["weekend_days"].to_numpy()
    res = optimize.minimize_scalar(
        lambda w: -_nb_loglik(lam, r, x, wd + w * we, c), bounds=(0.01, 2.0), method="bounded",
        options={"xatol": 1e-4},
    )
    return float(res.x)


def estimate_demand(product_intervals: pd.DataFrame, product_ids=None) -> tuple[pd.DataFrame, float]:
    """Fit the demand model; returns (per-product table, weekend_factor).

    ``uplift_vs_sales`` compares the censoring-corrected weekday mean with the
    plain sales rate on the same intervals, i.e. the demand hidden by stock-outs.
    """
    params = fit_weekday_demand(product_intervals, product_ids)
    w = estimate_weekend_factor(product_intervals, params)
    counts = product_intervals.groupby("product_id").agg(
        n_intervals=("units_sold", "size"), n_censored=("censored", "sum")
    )
    table = params.join(counts, on="product_id")
    table["share"] = table["mean_daily"] / table["mean_daily"].sum()
    table["uplift_vs_sales"] = table["mean_daily"] / table["naive_rate"] - 1
    return table.sort_values("mean_daily", ascending=False).reset_index(drop=True), w


__all__ = [
    "Fit",
    "estimate_demand",
    "estimate_weekend_factor",
    "fit_negative_binomial",
    "fit_poisson",
    "fit_weekday_demand",
]
