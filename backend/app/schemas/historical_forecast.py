"""Read contracts for the historical Report 4 experiment and IE-2 handoff."""

from datetime import date, datetime
from decimal import Decimal
from math import isfinite
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

Model = Literal["naive", "seasonal_naive", "holt_winters", "lightgbm"]
Method = Literal["naive", "seasonal_naive", "damped_holt", "seasonal_holt_winters", "lightgbm"]
Variant = Literal["damped_holt", "seasonal_holt_winters"]
ABCClass = Literal["A", "B", "C"]


class Stored(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HorizonCoverage(BaseModel):
    product_weeks: int
    positive_actual_weeks: int
    stockout_flagged_weeks: int
    origin_ineligible_weeks: int


class ExperimentCoverage(BaseModel):
    evaluation_products: int
    planning_candidates: int
    exclusions: dict[str, int]
    horizons: dict[str, HorizonCoverage]
    planning_statuses: dict[str, int]


class OperatorPeriod(BaseModel):
    visits: int
    units_sold: int
    gross_profit: Decimal
    slot_observations: int
    empty_slot_observations: int


class OperatorBaseline(BaseModel):
    previous_13_weeks: OperatorPeriod
    evaluation_period: OperatorPeriod


class RunSummary(Stored):
    run_id: UUID
    created_at: datetime
    protocol: Literal["report4-rolling-origin-v1"]
    pos_id: int
    evaluation_start: date
    evaluation_end: date
    planning_origin: date
    planning_horizon: int
    coverage: ExperimentCoverage


class ProductSummary(Stored):
    product_id: int
    product_name: str
    first_observed_week: date | None
    last_observed_week: date | None
    initial_training_weeks: int
    observed_test_weeks: int
    evaluation_eligible: bool
    exclusion_reason: str | None
    abc_retrospective: ABCClass | None
    abc_training: ABCClass | None
    mase_scale: float | None
    zero_share_train: float | None
    intermittent: bool | None
    planning_candidate: bool


class RunDetail(RunSummary):
    canonical_sha256: str
    settings: dict
    operator_baseline: OperatorBaseline
    products: list[ProductSummary]


class MetricValues(BaseModel):
    mae: float | None
    mase: float | None
    mape: float | None
    wape: float | None
    bias: float | None
    undefined: dict[str, str]
    scheduled_count: int
    observed_count: int
    paired_count: int
    positive_actual_count: int
    zero_actual_count: int
    mape_count: int
    mase_product_count: int
    product_count: int
    failed_count: int
    ineligible_count: int
    fallback_count: int


class MetricRow(Stored):
    model: Model
    scope: Literal["overall", "product", "stockout", "abc_retrospective", "abc_training", "intermittency", "holt_variant"]
    group_key: str
    metrics: MetricValues


class EvaluationPoint(Stored):
    model: Model
    origin_week: date
    target_week: date
    actual_units: int
    predicted_units: float | None
    status: Literal["ok", "fallback", "failed", "ineligible"]
    reason: str | None
    actual_method: Method | None
    holt_variant: Variant | None
    stockout_flagged: bool
    training_weeks: int


class EvaluationRead(BaseModel):
    run_id: UUID
    horizon: Literal[1, 4]
    product_id: int | None
    metrics: list[MetricRow]
    common_metrics: list[MetricRow]
    points: list[EvaluationPoint]
    best_product_mae_models: list[Model]


class HandoffRow(Stored):
    product_id: int
    product_name: str
    abc_class: ABCClass | None = Field(validation_alias="abc_training")
    planning_status: Literal["not_candidate", "ineligible", "failed", "ok"]
    planning_reason: str | None
    requested_method: Variant | None
    actual_method: Variant | None
    forecast_week: float | None
    forecast_total: float | None
    sigma_week: float | None
    residual_count: int | None
    zero_share_train: float | None
    stockout_flagged_training_week_share: float | None
    slot_observations_pre8: int | None
    empty_slot_observations_pre8: int | None
    slots_observed: int | None
    slot_capacity: Decimal | None
    unit_price: Decimal | None
    unit_cost: Decimal | None
    unit_margin: Decimal | None

    @computed_field
    @property
    def assortment_input_ready(self) -> bool:
        forecast = (self.forecast_week, self.forecast_total, self.sigma_week)
        observed = (self.slot_capacity, self.unit_price, self.unit_cost, self.unit_margin)
        return (
            self.planning_status == "ok" and self.actual_method is not None
            and all(value is not None and isfinite(value) and value >= 0 for value in forecast)
            and all(value is not None and value.is_finite() for value in observed)
            and self.slot_capacity is not None and self.slot_capacity > 0
            and bool(self.slots_observed and self.slots_observed > 0)
            and bool(self.residual_count and self.residual_count > 0)
        )


class PlanningContext(Stored):
    run_id: UUID
    planning_origin: date
    planning_cutoff: datetime
    planning_horizon: int
    planning_visit_id: int
    planning_visited_at: datetime
    planned_visits_per_week: float
    observed_slot_count: int
    classification_cutoff: date
    residual_ddof: Literal[0]
    currency: None


class HandoffRead(PlanningContext):
    products: list[HandoffRow]


class PlanningValue(Stored):
    target_week: date
    predicted_units: float


class ProductPlanningRead(PlanningContext):
    product: HandoffRow
    values: list[PlanningValue]
