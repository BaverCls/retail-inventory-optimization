"""Read persisted forecasts without fitting models in an API request."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.forecast import ForecastModel, ForecastProduct, ForecastRun, ForecastValue
from app.models.retail import Product
from app.schemas.forecast import (
    ForecastDetail, ForecastPoint, ForecastRunRead, ForecastSeries, ForecastSummary,
    ModelRead, SeriesKind,
)

LATEST = (ForecastRun.created_at.desc(), ForecastRun.run_id.desc())


def summary(product: ForecastProduct, run: ForecastRun, name: str) -> ForecastSummary:
    return ForecastSummary(
        product_id=product.product_id,
        product_name=name,
        run=ForecastRunRead.model_validate(run),
        present_at_final_visit=product.present_at_final_visit,
        observed_weeks=product.observed_weeks,
        usable_weeks=product.usable_weeks,
        zero_sales_weeks=product.zero_sales_weeks,
        preferred_model=product.preferred_model,
        comparison_reason=product.comparison_reason,
    )


def forecast_catalog(session: Session) -> list[ForecastSummary]:
    ranked = (
        select(
            ForecastProduct.product_id,
            ForecastProduct.run_id,
            func.row_number().over(
                partition_by=ForecastProduct.product_id, order_by=LATEST
            ).label("rank"),
        )
        .join(ForecastRun, ForecastRun.run_id == ForecastProduct.run_id)
        .subquery()
    )
    rows = session.execute(
        select(ForecastProduct, ForecastRun, Product.name)
        .join(ranked, (ranked.c.run_id == ForecastProduct.run_id)
              & (ranked.c.product_id == ForecastProduct.product_id))
        .join(ForecastRun, ForecastRun.run_id == ForecastProduct.run_id)
        .join(Product, Product.product_id == ForecastProduct.product_id)
        .where(ranked.c.rank == 1)
        .order_by(ForecastProduct.product_id)
    )
    return [summary(product, run, name) for product, run, name in rows]


def forecast_detail(session: Session, product_id: int, run_id: UUID | None) -> ForecastDetail | None:
    statement = (
        select(ForecastProduct, ForecastRun, Product.name)
        .join(ForecastRun, ForecastRun.run_id == ForecastProduct.run_id)
        .join(Product, Product.product_id == ForecastProduct.product_id)
        .where(ForecastProduct.product_id == product_id)
    )
    if run_id is not None:
        statement = statement.where(ForecastProduct.run_id == run_id)
    row = session.execute(statement.order_by(*LATEST).limit(1)).one_or_none()
    if row is None:
        return None
    product, run, name = row
    models = session.scalars(
        select(ForecastModel)
        .where(ForecastModel.run_id == run.run_id, ForecastModel.product_id == product_id)
        .order_by(ForecastModel.model)
    )
    train_end = product.evaluation_train_end
    return ForecastDetail(
        **summary(product, run, name).model_dump(),
        run_settings=run.settings,
        input_sha256=product.input_sha256,
        window_start=product.window_start,
        window_end=product.window_end,
        evaluation_train_start=product.window_start if train_end else None,
        evaluation_train_end=train_end,
        test_start=train_end + timedelta(weeks=1) if train_end else None,
        test_end=product.window_end if train_end else None,
        test_zero_weeks=product.test_zero_weeks,
        mase_scale=product.mase_scale,
        models=[ModelRead.model_validate(model) for model in models],
    )


def forecast_series(
    session: Session, product_id: int, run_id: UUID | None, kind: SeriesKind
) -> ForecastSeries | None:
    detail = forecast_detail(session, product_id, run_id)
    if detail is None:
        return None
    points = session.scalars(
        select(ForecastValue)
        .where(
            ForecastValue.run_id == detail.run.run_id,
            ForecastValue.product_id == product_id,
            ForecastValue.kind == kind,
        )
        .order_by(ForecastValue.week_start, ForecastValue.model)
    )
    return ForecastSeries(
        kind=kind, forecast=detail,
        points=[ForecastPoint.model_validate(point) for point in points],
    )
