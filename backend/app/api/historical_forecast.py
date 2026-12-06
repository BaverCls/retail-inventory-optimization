"""Read-only historical forecast routes alongside the prototype API."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.api.errors import DATABASE_UNAVAILABLE, not_found
from app.api.retail import DatabaseSession, ProductId
from app.models.historical_forecast import Report4Product, Report4Run
from app.schemas.historical_forecast import EvaluationRead, HandoffRead, ProductPlanningRead, RunDetail, RunSummary
from app.services import historical_forecast_reads

router = APIRouter(prefix="/api/v1/forecasting/report-4/runs", tags=["Report 4 forecasts"],
                   responses={503: DATABASE_UNAVAILABLE})
RUN_MISSING = "Report 4 forecast run not found"
PRODUCT_MISSING = "Report 4 run or product not found"


def require_run(session: DatabaseSession, run_id: UUID) -> Report4Run:
    run = session.get(Report4Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=RUN_MISSING)
    return run


def require_product(session: DatabaseSession, run_id: UUID, product_id: int) -> Report4Product:
    product = session.get(Report4Product, (run_id, product_id))
    if product is None:
        raise HTTPException(status_code=404, detail=PRODUCT_MISSING)
    return product


@router.get("")
def runs(session: DatabaseSession, limit: Annotated[int, Query(ge=1, le=100)] = 50,
         offset: Annotated[int, Query(ge=0)] = 0) -> list[RunSummary]:
    return historical_forecast_reads.list_runs(session, limit, offset)


@router.get("/{run_id}", responses=not_found(RUN_MISSING))
def run_detail(run_id: UUID, session: DatabaseSession) -> RunDetail:
    return historical_forecast_reads.detail(session, require_run(session, run_id))


@router.get("/{run_id}/evaluation", responses=not_found(PRODUCT_MISSING))
def run_evaluation(
    run_id: UUID, session: DatabaseSession, horizon: Literal["1", "4"] = "1",
    product_id: Annotated[int | None, Query(ge=0, le=2**31 - 1)] = None,
) -> EvaluationRead:
    require_run(session, run_id)
    if product_id is not None:
        require_product(session, run_id, product_id)
    return historical_forecast_reads.evaluation(session, run_id, 1 if horizon == "1" else 4, product_id)


@router.get("/{run_id}/handoff", responses=not_found(RUN_MISSING))
def run_handoff(run_id: UUID, session: DatabaseSession) -> HandoffRead:
    return historical_forecast_reads.handoff(session, require_run(session, run_id))


@router.get("/{run_id}/products/{product_id}/planning", responses=not_found(PRODUCT_MISSING))
def product_planning(run_id: UUID, product_id: ProductId, session: DatabaseSession) -> ProductPlanningRead:
    return historical_forecast_reads.planning(session, require_run(session, run_id), require_product(session, run_id, product_id))
