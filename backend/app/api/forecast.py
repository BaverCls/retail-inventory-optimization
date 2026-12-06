"""Versioned read endpoints for completed forecast runs."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.api.errors import DATABASE_UNAVAILABLE, not_found
from app.db.session import get_session
from app.schemas.forecast import ForecastDetail, ForecastSeries, ForecastSummary
from app.services import forecast_reads

router = APIRouter(
    prefix="/api/v1/forecasts", tags=["forecasts"], responses={503: DATABASE_UNAVAILABLE},
)
DatabaseSession = Annotated[Session, Depends(get_session)]
ProductId = Annotated[int, Path(ge=0, le=2**31 - 1)]
FORECAST_NOT_FOUND = not_found("Forecast run not found for product")


def require_result(result):
    if result is None:
        raise HTTPException(status_code=404, detail="Forecast run not found for product")
    return result


@router.get("")
def list_forecasts(session: DatabaseSession) -> list[ForecastSummary]:
    return forecast_reads.forecast_catalog(session)


@router.get("/{product_id}", responses=FORECAST_NOT_FOUND)
def detail(product_id: ProductId, session: DatabaseSession, run_id: UUID | None = None) -> ForecastDetail:
    return require_result(forecast_reads.forecast_detail(session, product_id, run_id))


@router.get("/{product_id}/evaluation", responses=FORECAST_NOT_FOUND)
def evaluation(product_id: ProductId, session: DatabaseSession, run_id: UUID | None = None) -> ForecastSeries:
    return require_result(forecast_reads.forecast_series(session, product_id, run_id, "evaluation"))


@router.get("/{product_id}/future", responses=FORECAST_NOT_FOUND)
def future(product_id: ProductId, session: DatabaseSession, run_id: UUID | None = None) -> ForecastSeries:
    return require_result(forecast_reads.forecast_series(session, product_id, run_id, "future"))
