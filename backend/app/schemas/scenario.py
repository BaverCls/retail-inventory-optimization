"""Saved what-if scenario results (model-generated, read-only)."""

from pydantic import BaseModel


class KpiValue(BaseModel):
    mean: float | None
    ci_low: float | None
    ci_high: float | None
    unit: str


class KpiDefinition(BaseModel):
    unit: str
    meaning: str


class DemandModel(BaseModel):
    distribution: str
    weekend_factor: float
    weekend_sd: float
    products: int


class WalkAwayProbability(BaseModel):
    value: float
    supported_range: tuple[float, float]
    kind: str


class ScenarioSummary(BaseModel):
    scenario_id: str
    group: str
    description: str
    visit_schedule: str
    visits_per_week: int
    slot_allocation: str
    replenishment_policy: str
    demand_multiplier: float
    walk_away_prob: float
    horizon_days: int
    replications: int
    seed: int
    slots_used: int
    products_on_shelf: int
    shelf_units: int
    kpis: dict[str, KpiValue]


class ScenarioSet(BaseModel):
    title: str
    status: str
    data_source: str
    demand_model: DemandModel
    walk_away_prob: WalkAwayProbability
    horizon_days: int
    replications: int
    start: str
    assumptions: list[str]
    how_to_read: str
    kpi_definitions: dict[str, KpiDefinition]
    scenarios: list[ScenarioSummary]


class ScenarioProduct(BaseModel):
    product_id: int
    name: str
    demand: float | None
    first_choice_sales: float | None
    substitute_sales: float | None
    lost_sales: float | None
    stockout_days: float | None
    fill_rate_first_choice: float | None
    share: float | None
    slots: int
    shelf_units: int


class ScenarioDetail(ScenarioSummary):
    products: list[ScenarioProduct]
