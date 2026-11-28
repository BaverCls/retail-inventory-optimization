"""Adapt recorded slot assignments and saved forecasts for the provisional run."""

from collections import defaultdict
from datetime import timedelta
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from math import isfinite

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.forecast import ForecastModel, ForecastProduct, ForecastRun, ForecastValue
from app.models.retail import Product, SlotVisit, Visit, WeeklyProductSale
from app.optimization import CONTRIBUTION_QUANTUM, OptimizationInputError
from app.schemas.optimization import CandidateRead, Exclusion
from app.services.retail import latest_visit


def forecast_candidates(
    session: Session, run: ForecastRun,
) -> tuple[Visit, list[CandidateRead], list[Exclusion]]:
    visit = latest_visit(session)
    anchor_week = session.scalar(select(func.max(WeeklyProductSale.week_start)))
    if visit is None or run.anchor_week != anchor_week:
        raise OptimizationInputError("Forecast demo requires a run anchored to the latest reporting week")
    expected_weeks = [
        run.anchor_week + timedelta(weeks=week) for week in range(1, run.horizon_weeks + 1)
    ]
    if not expected_weeks:
        raise OptimizationInputError("Forecast demo requires a positive source forecast horizon")

    latest_slots = session.execute(
        select(Product.product_id, Product.name, func.count(SlotVisit.slot_id))
        .join(SlotVisit, SlotVisit.product_id == Product.product_id)
        .where(SlotVisit.visit_id == visit.visit_id)
        .group_by(Product.product_id, Product.name)
        .order_by(Product.product_id)
    ).all()
    forecasts = {
        row.product_id: (row, model)
        for row, model in session.execute(
            select(ForecastProduct, ForecastModel)
            .outerjoin(ForecastModel, (ForecastModel.run_id == ForecastProduct.run_id)
                       & (ForecastModel.product_id == ForecastProduct.product_id)
                       & (ForecastModel.model == ForecastProduct.preferred_model))
            .where(ForecastProduct.run_id == run.run_id)
        )
    }
    predictions = defaultdict(list)
    for point in session.scalars(
        select(ForecastValue)
        .join(ForecastProduct, (ForecastProduct.run_id == ForecastValue.run_id)
              & (ForecastProduct.product_id == ForecastValue.product_id)
              & (ForecastProduct.preferred_model == ForecastValue.model))
        .where(ForecastValue.run_id == run.run_id, ForecastValue.kind == "future")
        .order_by(ForecastValue.week_start)
    ):
        predictions[point.product_id].append(point)

    candidates, exclusions = [], []
    for product_id, name, slot_count in latest_slots:
        forecast, model = forecasts.get(product_id, (None, None))
        points = predictions[product_id]
        if forecast is None:
            exclusions.append(Exclusion(product_id=product_id, reason="missing_forecast_product"))
        elif not forecast.present_at_final_visit:
            exclusions.append(Exclusion(product_id=product_id, reason="inactive_in_source_run"))
        elif not forecast.preferred_model:
            exclusions.append(Exclusion(
                product_id=product_id, reason="no_preferred_model", detail=forecast.comparison_reason,
            ))
        elif model is None:
            exclusions.append(Exclusion(product_id=product_id, reason="missing_preferred_model"))
        elif model.evaluation_status != "ok" or model.future_status != "ok":
            failed_evaluation = model.evaluation_status != "ok"
            exclusions.append(Exclusion(
                product_id=product_id,
                reason="preferred_evaluation_unavailable" if failed_evaluation else "preferred_future_unavailable",
                detail=model.evaluation_reason if failed_evaluation else model.future_reason,
            ))
        elif [point.week_start for point in points] != expected_weeks:
            exclusions.append(Exclusion(product_id=product_id, reason="incomplete_preferred_future_series"))
        elif any(not isfinite(point.predicted_units) or point.predicted_units < 0 for point in points):
            exclusions.append(Exclusion(product_id=product_id, reason="invalid_preferred_future_value"))
        else:
            with localcontext(prec=50, rounding=ROUND_HALF_EVEN) as context:
                # Read stored floats through their decimal spelling and round the horizon sum once.
                total = sum(Decimal(str(point.predicted_units)) for point in points)
                if total >= 10**12:
                    raise OptimizationInputError(f"Forecast contribution exceeds input precision for {product_id}")
                contribution = total.quantize(CONTRIBUTION_QUANTUM, context=context)
            candidates.append(CandidateRead(
                product_id=product_id, product_name=name, contribution=contribution,
                capacity_requirement=slot_count, forecast_model=model.model,
            ))
    return visit, candidates, exclusions
