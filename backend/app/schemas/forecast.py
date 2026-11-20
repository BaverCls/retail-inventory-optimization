"""Public read models for persisted CENG-1 forecasting results."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

ModelName = Literal["holt_winters", "gradient_boosting"]
SeriesKind = Literal["evaluation", "future"]


class ForecastRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: UUID
    created_at: datetime
    anchor_week: date
    horizon_weeks: int
    holdout_weeks: int


class ForecastSummary(BaseModel):
    product_id: int
    product_name: str
    run: ForecastRunRead
    present_at_final_visit: bool
    observed_weeks: int
    usable_weeks: int
    zero_sales_weeks: int
    preferred_model: ModelName | None
    comparison_reason: str


class ModelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model: ModelName
    evaluation_status: Literal["ok", "failed", "ineligible"]
    evaluation_reason: str | None
    evaluation_config: dict | None
    mape: float | None
    mase: float | None
    future_status: Literal["ok", "failed", "skipped"]
    future_reason: str | None
    future_config: dict | None


class ForecastDetail(ForecastSummary):
    run_settings: dict
    input_sha256: str
    window_start: date | None
    window_end: date | None
    evaluation_train_start: date | None
    evaluation_train_end: date | None
    test_start: date | None
    test_end: date | None
    test_zero_weeks: int | None
    mase_scale: float | None
    models: list[ModelRead]


class ForecastPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model: ModelName
    week_start: date
    predicted_units: float
    actual_units: int | None


class ForecastSeries(BaseModel):
    kind: SeriesKind
    forecast: ForecastDetail
    points: list[ForecastPoint]
