from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Allocation(Result):
    product_id: int
    name: str
    abc: str
    observed_slots: Annotated[int, Field(ge=1)]
    dp_slots: Annotated[int, Field(ge=0, le=5)]
    greedy_slots: Annotated[int, Field(ge=0, le=5)]
    capacity: Annotated[int, Field(gt=0)]
    reorder_point: Annotated[int, Field(ge=0)]
    target_stock: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def check_policy(self):
        if self.target_stock != self.capacity * self.dp_slots or self.reorder_point > self.target_stock:
            raise ValueError("Invalid IE-2 threshold or target")
        return self


class Performance(Result):
    visits: int
    refills: int
    fill_rate: Annotated[float, Field(ge=0, le=1)]
    lost_sales: Annotated[float, Field(ge=0)]
    net_contribution: float


class Schedule(Result):
    visits_per_week: int
    weekdays: list[int]
    review_days: Annotated[float, Field(gt=0)]
    dp_objective: float
    greedy_objective: float
    observed_objective: float
    performance: Performance
    products: list[Allocation]

    @model_validator(mode="after")
    def check_allocation(self):
        if (
            len({p.product_id for p in self.products}) != 25
            or len(self.products) != 25
            or sum(p.observed_slots for p in self.products) != 32
            or sum(p.dp_slots for p in self.products) > 32
            or sum(p.greedy_slots for p in self.products) > 32
            or self.dp_objective + 1e-6 < self.greedy_objective
        ):
            raise ValueError("Invalid IE-2 allocation")
        return self


class Plan(Result):
    forecast_run_id: UUID
    handoff_sha256: str
    submitted_inputs_sha256: str
    schedules: list[Schedule]
    baseline: Performance

    @model_validator(mode="after")
    def check_schedules(self):
        if [s.visits_per_week for s in self.schedules] != [1, 2, 3, 5]:
            raise ValueError("Expected the four submitted fixed visit schedules")
        if any({p.product_id for p in s.products} != {p.product_id for p in self.schedules[0].products}
               for s in self.schedules):
            raise ValueError("IE-2 schedules disagree on the candidate cohort")
        return self


class SavedPlan(BaseModel):
    run_id: UUID
    plan: Plan
