"""Query saved Report 4 results without recalculating any forecasts."""

from datetime import datetime, time
from math import isclose
from typing import get_args
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.forecast_metrics import common_metric_rows
from app.models.historical_forecast import Report4Evaluation, Report4Metric, Report4PlanningValue, Report4Product, Report4Run
from app.schemas.historical_forecast import (
    EvaluationRead, HandoffRead, Model, PlanningContext, ProductPlanningRead, RunDetail, RunSummary,
)


def list_runs(session: Session, limit: int, offset: int):
    return session.scalars(select(Report4Run).order_by(
        Report4Run.created_at.desc(), Report4Run.run_id.desc()
    ).limit(limit).offset(offset)).all()


def products_for_run(run_id: UUID):
    return select(Report4Product).where(Report4Product.run_id == run_id).order_by(Report4Product.product_id)


def detail(session: Session, run: Report4Run) -> RunDetail:
    return RunDetail(
        **RunSummary.model_validate(run).model_dump(),
        canonical_sha256=run.canonical_sha256, settings=run.settings, operator_baseline=run.operator_baseline,
        products=session.scalars(products_for_run(run.run_id)).all(),
    )


def product_mae_ties(rows: list[Report4Metric]) -> list[str]:
    scores = {row.model: row.metrics["mae"] for row in rows
              if row.metrics["paired_count"] == row.metrics["scheduled_count"] and row.metrics["mae"] is not None}
    if len(scores) != 4:
        return []
    lowest = min(scores.values())
    return [model for model, value in scores.items() if isclose(value, lowest, rel_tol=1e-9, abs_tol=1e-9)]


def evaluation(session: Session, run_id: UUID, horizon, product_id: int | None) -> EvaluationRead:
    filters = Report4Metric.scope != "product"
    if product_id is not None:
        filters = or_(filters, and_(Report4Metric.scope == "product", Report4Metric.group_key == str(product_id)))
    metrics = session.scalars(select(Report4Metric).where(
        Report4Metric.run_id == run_id, Report4Metric.horizon == horizon, filters,
    ).order_by(Report4Metric.scope, Report4Metric.group_key, Report4Metric.model)).all()
    stored_points = session.execute(select(Report4Evaluation.__table__).where(
        Report4Evaluation.run_id == run_id, Report4Evaluation.horizon == horizon,
    ).order_by(Report4Evaluation.target_week, Report4Evaluation.model)).mappings().all()
    cohort = {
        product.product_id: dict(
            abc_retrospective=product.abc_retrospective, abc_training=product.abc_training,
            intermittent=product.intermittent, mase_scale=product.mase_scale,
        )
        for product in session.scalars(products_for_run(run_id))
    }
    common = common_metric_rows(stored_points, cohort, set(get_args(Model)))
    return EvaluationRead(
        run_id=run_id, horizon=horizon, product_id=product_id, metrics=metrics,
        common_metrics=[row for row in common if row["scope"] != "product" or row["group_key"] == str(product_id)],
        points=[dict(point) for point in stored_points if point["product_id"] == product_id],
        best_product_mae_models=product_mae_ties([row for row in metrics if row.scope == "product"]),
    )


def planning_context(run: Report4Run) -> PlanningContext:
    return PlanningContext(
        run_id=run.run_id, planning_origin=run.planning_origin, planning_horizon=run.planning_horizon,
        planning_cutoff=datetime.combine(run.evaluation_start, time.min),
        planning_visit_id=run.planning_visit_id, planning_visited_at=run.planning_visited_at,
        planned_visits_per_week=run.planned_visits_per_week, observed_slot_count=run.observed_slot_count,
        classification_cutoff=run.planning_origin, residual_ddof=run.settings["residual_ddof"],
        currency=run.settings["currency"],
    )


def handoff(session: Session, run: Report4Run) -> HandoffRead:
    products = session.scalars(products_for_run(run.run_id).where(Report4Product.planning_candidate)).all()
    return HandoffRead(**planning_context(run).model_dump(), products=products)


def planning(session: Session, run: Report4Run, product: Report4Product) -> ProductPlanningRead:
    values = session.scalars(select(Report4PlanningValue).where(
        Report4PlanningValue.run_id == run.run_id, Report4PlanningValue.product_id == product.product_id,
    ).order_by(Report4PlanningValue.target_week)).all()
    return ProductPlanningRead(**planning_context(run).model_dump(), product=product, values=values)
