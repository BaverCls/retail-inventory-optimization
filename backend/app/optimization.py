"""Deterministic 0/1 Knapsack comparison with exact decimal objectives."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Context, Decimal
from fractions import Fraction
from time import perf_counter_ns
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_CAPACITY = 100_000
MAX_DP_CELLS = 2_000_000
CONTRIBUTION_PLACES = 6
CONTRIBUTION_SCALE = 10**CONTRIBUTION_PLACES
CONTRIBUTION_QUANTUM = Decimal(1).scaleb(-CONTRIBUTION_PLACES)

Algorithm = Literal["greedy", "dynamic_programming"]
ProductId = Annotated[int, Field(strict=True, ge=0, le=2**31 - 1)]
Capacity = Annotated[int, Field(strict=True, ge=0, le=MAX_CAPACITY)]


class OptimizationInputError(ValueError):
    """The run cannot be constructed from the supplied inputs."""


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    product_id: ProductId
    contribution: Decimal = Field(max_digits=18, decimal_places=CONTRIBUTION_PLACES, allow_inf_nan=False)
    capacity_requirement: int = Field(strict=True, gt=0, le=2**31 - 1)

    @field_validator("contribution", mode="before")
    @classmethod
    def require_exact_value(cls, value):
        if isinstance(value, bool) or not isinstance(value, (Decimal, int, str)):
            raise ValueError("Use a decimal string or integer for contribution")
        return value

    @field_validator("contribution")
    @classmethod
    def canonicalize_precision(cls, value: Decimal) -> Decimal:
        return value.quantize(CONTRIBUTION_QUANTUM, context=Context(prec=18))

    @property
    def scaled_contribution(self) -> int:
        numerator, denominator = self.contribution.as_integer_ratio()
        return numerator * CONTRIBUTION_SCALE // denominator


class KnapsackInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    total_capacity: Capacity
    candidates: tuple[Candidate, ...]

    @model_validator(mode="after")
    def validate_problem(self):
        if len({item.product_id for item in self.candidates}) != len(self.candidates):
            raise ValueError("Duplicate candidate product IDs")
        eligible_count = sum(
            item.contribution > 0 and item.capacity_requirement <= self.total_capacity
            for item in self.candidates
        )
        if eligible_count * (self.total_capacity + 1) > MAX_DP_CELLS:
            raise ValueError(f"Dynamic Programming grid exceeds {MAX_DP_CELLS:,} cells")
        return self


@dataclass(frozen=True)
class AlgorithmResult:
    algorithm: Algorithm
    selected_product_ids: tuple[int, ...]
    objective_value: Decimal
    capacity_used: int
    remaining_capacity: int
    capacity_utilization: float | None
    runtime_ns: int
    status: Literal["ok"] = "ok"

    @property
    def selected_count(self) -> int:
        return len(self.selected_product_ids)


@dataclass(frozen=True)
class Comparison:
    greedy: AlgorithmResult
    dynamic_programming: AlgorithmResult
    objective_difference: Decimal
    relative_objective_gap: float | None


def _greedy(candidates: list[Candidate], capacity: int) -> list[Candidate]:
    ranked = sorted(
        candidates,
        key=lambda item: (-Fraction(item.scaled_contribution, item.capacity_requirement), item.product_id),
    )
    selected = []
    for item in ranked:
        if item.capacity_requirement <= capacity:
            selected.append(item)
            capacity -= item.capacity_requirement
    return selected


def _dynamic_programming(candidates: list[Candidate], capacity: int) -> list[Candidate]:
    ordered = sorted(candidates, key=lambda item: item.product_id)
    best = [0] * (capacity + 1)
    decisions = []
    for item in ordered:
        weight, value = item.capacity_requirement, item.scaled_contribution
        take = bytearray(capacity + 1)
        # Descending capacity keeps the preceding item's values available in this row.
        for available in range(capacity, weight - 1, -1):
            with_item = best[available - weight] + value
            if with_item > best[available]:
                best[available] = with_item
                take[available] = 1
        decisions.append(take)

    selected = []
    for item, take in zip(reversed(ordered), reversed(decisions), strict=True):
        if take[capacity]:
            selected.append(item)
            capacity -= item.capacity_requirement
    return selected


def _measure(
    algorithm: Algorithm, solve: Callable[[list[Candidate], int], list[Candidate]], problem: KnapsackInput,
) -> tuple[AlgorithmResult, int]:
    start = perf_counter_ns()
    capacity = problem.total_capacity
    eligible = [
        item for item in problem.candidates
        if item.contribution > 0 and item.capacity_requirement <= capacity
    ]
    selected = solve(eligible, capacity) if eligible else []
    runtime_ns = perf_counter_ns() - start
    scaled_objective = sum(item.scaled_contribution for item in selected)
    used = sum(item.capacity_requirement for item in selected)
    return AlgorithmResult(
        algorithm=algorithm,
        selected_product_ids=tuple(sorted(item.product_id for item in selected)),
        objective_value=_contribution(scaled_objective),
        capacity_used=used,
        remaining_capacity=capacity - used,
        capacity_utilization=used / capacity if capacity else None,
        runtime_ns=runtime_ns,
    ), scaled_objective


def _contribution(scaled_value: int) -> Decimal:
    # Use sufficient precision independent of the caller's decimal context.
    return Decimal(scaled_value).scaleb(-CONTRIBUTION_PLACES, context=Context(prec=24))


def compare(problem: KnapsackInput) -> Comparison:
    greedy, greedy_value = _measure("greedy", _greedy, problem)
    exact, optimum = _measure("dynamic_programming", _dynamic_programming, problem)
    difference = optimum - greedy_value
    if difference < 0:
        raise RuntimeError("Dynamic Programming objective is below Greedy objective")
    return Comparison(greedy, exact, _contribution(difference), difference / optimum if optimum else None)
