"""Report 4 coverage and metrics, with percentages represented as fractions."""

from collections import defaultdict
from math import isfinite
from statistics import mean

from app.forecasting import naive_scale


def initial_scale(units: list[int]) -> float | None:
    if len(units) < 2:
        return None
    return naive_scale(units) or None


def score(rows: list[dict], scales: dict[int, float | None]) -> dict:
    observed = [row for row in rows if row["actual_units"] is not None]
    paired = [row for row in observed if row["predicted_units"] is not None]
    positive = [row for row in observed if row["actual_units"] > 0]
    errors = [(row, row["predicted_units"] - row["actual_units"]) for row in paired]
    absolute = [abs(error) for _, error in errors]
    scaled = defaultdict(list)
    for row, error in errors:
        scale = scales.get(row["product_id"])
        if scale:
            scaled[row["product_id"]].append(abs(error) / scale)
    positive_errors = [abs(error) / row["actual_units"] for row, error in errors if row["actual_units"] > 0]
    total = sum(row["actual_units"] for row in paired)
    values = {
        "mae": mean(absolute) if absolute else None,
        "mase": mean(mean(errors) for errors in scaled.values()) if scaled else None,
        "mape": mean(positive_errors) if positive_errors else None,
        "wape": sum(absolute) / total if total else None,
        "bias": sum(error for _, error in errors) / total if total else None,
    }
    reason = {
        "mae": "no_paired_predictions",
        "mase": "undefined_training_scale" if paired else "no_paired_predictions",
        "mape": "no_positive_paired_actuals",
        "wape": "zero_paired_actual_total" if paired else "no_paired_predictions",
        "bias": "zero_paired_actual_total" if paired else "no_paired_predictions",
    }
    return dict(
        values,
        undefined={metric: reason[metric] for metric, value in values.items() if value is None},
        scheduled_count=len(rows), observed_count=len(observed), paired_count=len(paired),
        positive_actual_count=len(positive), zero_actual_count=len(observed) - len(positive),
        mape_count=len(positive_errors), mase_product_count=len(scaled),
        product_count=len({row["product_id"] for row in rows}),
        failed_count=sum(row["status"] == "failed" for row in rows),
        ineligible_count=sum(row["status"] == "ineligible" for row in rows),
        fallback_count=sum(row["status"] == "fallback" for row in rows),
    )


def metric_rows(points: list[dict], products: dict[int, dict]) -> list[dict]:
    groups = defaultdict(list)
    for point in points:
        pid = point["product_id"]
        product = products[pid]
        stockout = "flagged" if point["stockout_flagged"] else "unflagged"
        categories = [
            ("overall", "all"), ("product", str(pid)), ("stockout", stockout),
            ("intermittency", "intermittent" if product["intermittent"] else "regular"),
            ("abc_retrospective", product["abc_retrospective"] or "unclassified"),
            ("abc_training", product["abc_training"] or "unclassified"),
            ("holt_variant", point["holt_variant"] or "unavailable"),
        ]
        for scope, group in categories:
            groups[point["horizon"], point["model"], scope, group].append(point)
    scales = {pid: row["mase_scale"] for pid, row in products.items()}
    return [
        dict(horizon=horizon, model=model, scope=scope, group_key=group, metrics=score(rows, scales))
        for (horizon, model, scope, group), rows in sorted(groups.items())
    ]


def common_metric_rows(points: list[dict], products: dict[int, dict], models: set[str]) -> list[dict]:
    """Score all methods on the intersection of successful observed product-weeks."""
    paired_models = defaultdict(set)
    for point in points:
        if point["status"] not in ("ok", "fallback"):
            continue
        estimate = point["predicted_units"]
        actual = point["actual_units"]
        if estimate is not None and isfinite(estimate) and actual is not None and isfinite(actual):
            paired_models[point["horizon"], point["product_id"], point["target_week"]].add(point["model"])
    common = [
        point for point in points
        if models <= paired_models[point["horizon"], point["product_id"], point["target_week"]]
        and point["model"] in models
    ]
    return metric_rows(common, products)
