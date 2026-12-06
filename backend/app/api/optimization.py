"""Read persisted CENG-1 assortment comparisons."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.errors import DATABASE_UNAVAILABLE, not_found
from app.db.session import get_session
from app.schemas.optimization import OptimizationDetail, OptimizationPage
from app.services import optimization_reads

router = APIRouter(
    prefix="/api/v1/optimization/runs", tags=["optimization"], responses={503: DATABASE_UNAVAILABLE},
)
DatabaseSession = Annotated[Session, Depends(get_session)]


@router.get("")
def list_runs(
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1, le=2**31 - 1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> OptimizationPage:
    return optimization_reads.list_runs(session, page, page_size)


@router.get("/{run_id}", responses=not_found("Optimization run not found"))
def detail(run_id: UUID, session: DatabaseSession) -> OptimizationDetail:
    result = optimization_reads.run_detail(session, run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Optimization run not found")
    return result
