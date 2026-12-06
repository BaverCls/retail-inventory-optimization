"""Read snapshots of completed optimization runs."""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.forecast import ForecastRun
from app.models.optimization import (
    OptimizationCandidate, OptimizationResult, OptimizationRun, OptimizationSelection,
)
from app.schemas.forecast import ForecastRunRead
from app.schemas.optimization import (
    AlgorithmRead, AlgorithmSummary, CandidateRead, OptimizationDetail, OptimizationPage,
    OptimizationRunRead, OptimizationSummary,
)


def _run_fields(run: OptimizationRun, forecast: ForecastRun | None) -> dict:
    fields = {key: getattr(run, key) for key in OptimizationRunRead.model_fields if key != "source_forecast_run"}
    fields["source_forecast_run"] = ForecastRunRead.model_validate(forecast) if forecast else None
    return fields


def _run_query():
    return select(OptimizationRun, ForecastRun).outerjoin(
        ForecastRun, ForecastRun.run_id == OptimizationRun.forecast_run_id,
    )


def _result_query():
    return select(OptimizationResult).order_by(OptimizationResult.algorithm.desc())


def list_runs(session: Session, page: int, page_size: int) -> OptimizationPage:
    total = session.scalar(select(func.count()).select_from(OptimizationRun))
    rows = session.execute(
        _run_query()
        .order_by(OptimizationRun.created_at.desc(), OptimizationRun.run_id.desc())
        .limit(page_size).offset((page - 1) * page_size)
    ).all()
    results = defaultdict(list)
    if rows:
        for result in session.scalars(_result_query().where(
            OptimizationResult.run_id.in_([run.run_id for run, _ in rows]),
        )):
            results[result.run_id].append(AlgorithmSummary.model_validate(result))
    return OptimizationPage(
        items=[
            OptimizationSummary(**_run_fields(run, forecast), results=results[run.run_id])
            for run, forecast in rows
        ],
        page=page, page_size=page_size, total=total,
    )


def run_detail(session: Session, run_id: UUID) -> OptimizationDetail | None:
    row = session.execute(_run_query().where(OptimizationRun.run_id == run_id)).one_or_none()
    if row is None:
        return None
    run, forecast = row
    candidates = session.scalars(
        select(OptimizationCandidate).where(OptimizationCandidate.run_id == run_id)
        .order_by(OptimizationCandidate.product_id)
    )
    selected = defaultdict(list)
    for selection in session.scalars(
        select(OptimizationSelection).where(OptimizationSelection.run_id == run_id)
        .order_by(OptimizationSelection.product_id)
    ):
        selected[selection.algorithm].append(selection.product_id)
    results = session.scalars(_result_query().where(OptimizationResult.run_id == run_id))
    return OptimizationDetail(
        **_run_fields(run, forecast),
        candidates=[CandidateRead.model_validate(candidate) for candidate in candidates],
        exclusions=run.exclusions,
        results=[
            AlgorithmRead(**AlgorithmSummary.model_validate(result).model_dump(),
                          selected_product_ids=selected[result.algorithm])
            for result in results
        ],
    )
