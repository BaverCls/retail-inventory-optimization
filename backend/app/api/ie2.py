from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.errors import DATABASE_UNAVAILABLE, not_found
from app.api.retail import DatabaseSession
from app.models.ie2 import IE2Run
from app.schemas.ie2 import SavedPlan

router = APIRouter(prefix="/api/v1/ie2", tags=["IE-2"], responses={503: DATABASE_UNAVAILABLE})


@router.get("/plan", responses=not_found("IE-2 plan not published"))
def latest(session: DatabaseSession) -> SavedPlan:
    run = session.scalar(select(IE2Run).order_by(IE2Run.created_at.desc(), IE2Run.run_id.desc()).limit(1))
    if run is None:
        raise HTTPException(status_code=404, detail="IE-2 plan not published")
    return SavedPlan(run_id=run.run_id, plan=run.payload)
