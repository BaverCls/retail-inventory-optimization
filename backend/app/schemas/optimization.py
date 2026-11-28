"""CENG-1 optimization manifests and read models."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, model_validator

from app.optimization import Algorithm, Candidate, Capacity, KnapsackInput
from app.schemas.forecast import ForecastRunRead, ModelName

Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
ApprovalStatus = Literal["provisional", "approved"]


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["observed", "derived", "model_generated", "assumed", "ie2_supplied"]
    description: Description


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    candidate_policy: Description
    contribution: Source
    capacity_requirement: Source
    total_capacity: Source


class ExplicitInputs(KnapsackInput):
    mode: Literal["explicit"]
    contribution_unit: Description
    capacity_unit: Description
    approval_status: ApprovalStatus
    approval_reference: Description | None = None
    provenance: Provenance

    @model_validator(mode="after")
    def validate_approval(self):
        if self.approval_status == "approved":
            if not self.approval_reference:
                raise ValueError("Approved inputs require an IE-2 approval reference")
            sources = (self.provenance.contribution, self.provenance.capacity_requirement,
                       self.provenance.total_capacity)
            if any(source.kind == "assumed" for source in sources):
                raise ValueError("Demonstration assumptions require provisional status")
        elif self.approval_reference is not None:
            raise ValueError("Approval references are for approved inputs")
        return self


class ForecastDemoInputs(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: Literal["forecast_demo"]
    total_capacity: Capacity


InputManifest = ExplicitInputs | ForecastDemoInputs
MANIFEST = TypeAdapter(Annotated[InputManifest, Field(discriminator="mode")])


class Exclusion(BaseModel):
    product_id: int
    reason: str
    detail: str | None = None


class CandidateRead(Candidate):
    model_config = ConfigDict(from_attributes=True)

    product_name: str
    forecast_model: ModelName | None


class AlgorithmSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    algorithm: Algorithm
    objective_value: Decimal
    selected_count: int
    capacity_used: int
    remaining_capacity: int
    capacity_utilization: float | None
    runtime_ns: int
    status: Literal["ok"]


class AlgorithmRead(AlgorithmSummary):
    selected_product_ids: list[int]


class OptimizationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: UUID
    created_at: datetime
    implementation_version: int
    mode: Literal["explicit", "forecast_demo"]
    approval_status: ApprovalStatus
    approval_reference: str | None
    provenance: Provenance
    source_forecast_run: ForecastRunRead | None
    source_visit_id: int | None
    source_visited_at: datetime | None
    total_capacity: int
    capacity_unit: str
    contribution_unit: str
    candidate_count: int
    excluded_count: int
    objective_difference: Decimal
    relative_objective_gap: float | None
    warnings: list[str]


class OptimizationSummary(OptimizationRunRead):
    results: list[AlgorithmSummary]


class OptimizationDetail(OptimizationRunRead):
    candidates: list[CandidateRead]
    exclusions: list[Exclusion]
    results: list[AlgorithmRead]


class OptimizationPage(BaseModel):
    items: list[OptimizationSummary]
    page: int
    page_size: int
    total: int
