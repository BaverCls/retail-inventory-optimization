"""Compose the liveness, historical data, and analytical result routes."""

import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import InterfaceError, OperationalError

from app.api.forecast import router as forecast_router
from app.api.analyst import router as analyst_router
from app.api.ie2 import router as ie2_router
from app.api.health import router as health_router
from app.api.optimization import router as optimization_router
from app.api.retail import router as retail_router
from app.api.historical_forecast import router as historical_forecast_router
from app.api.scenario import router as scenario_router
from app.core.config import DatabaseConfigurationError
from app.models import historical_forecast as _historical_forecast

load_dotenv(Path(__file__).resolve().parents[2] / ".env", interpolate=False)

app = FastAPI(title="Retail Decision Support — CENG-1", version="0.1.0")
app.include_router(health_router)
app.include_router(retail_router)
app.include_router(forecast_router)
app.include_router(historical_forecast_router)
app.include_router(optimization_router)
app.include_router(scenario_router)
app.include_router(ie2_router)
app.include_router(analyst_router)
logger = logging.getLogger(__name__)


@app.exception_handler(DatabaseConfigurationError)
@app.exception_handler(InterfaceError)
@app.exception_handler(OperationalError)
async def database_unavailable(_request: Request, exc: Exception) -> JSONResponse:
    logger.warning("Historical data database unavailable (%s)", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Historical data is unavailable"})
