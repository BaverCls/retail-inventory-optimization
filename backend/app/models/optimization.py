"""Immutable optimization inputs, outcomes, and product selections."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, JSON, Numeric, Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.retail import Base


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"
    __table_args__ = (
        Index("ix_optimization_runs_created_at", "created_at", "run_id"),
        Index("ix_optimization_runs_forecast_run_id", "forecast_run_id"),
        CheckConstraint("mode IN ('explicit', 'forecast_demo')", name="optimization_run_mode"),
        CheckConstraint(
            "(approval_status = 'provisional' AND approval_reference IS NULL)"
            " OR (approval_status = 'approved' AND approval_reference IS NOT NULL)",
            name="optimization_run_approval",
        ),
        CheckConstraint(
            "(mode = 'explicit' AND source_visit_id IS NULL AND source_visited_at IS NULL)"
            " OR (mode = 'forecast_demo' AND approval_status = 'provisional' AND forecast_run_id IS NOT NULL"
            " AND source_visit_id IS NOT NULL AND source_visited_at IS NOT NULL)",
            name="optimization_run_source",
        ),
        CheckConstraint(
            "total_capacity BETWEEN 0 AND 100000 AND candidate_count >= 0 AND excluded_count >= 0",
            name="optimization_run_input_bounds",
        ),
        CheckConstraint(
            "objective_difference >= 0 AND relative_objective_gap BETWEEN 0 AND 1",
            name="optimization_run_gap_bounds",
        ),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    implementation_version: Mapped[int]
    mode: Mapped[str] = mapped_column(Text)
    approval_status: Mapped[str] = mapped_column(Text)
    approval_reference: Mapped[str | None] = mapped_column(Text)
    provenance: Mapped[dict] = mapped_column(JSON)
    forecast_run_id: Mapped[UUID | None] = mapped_column(ForeignKey("forecast_runs.run_id"))
    source_visit_id: Mapped[int | None]
    source_visited_at: Mapped[datetime | None]
    total_capacity: Mapped[int]
    capacity_unit: Mapped[str] = mapped_column(Text)
    contribution_unit: Mapped[str] = mapped_column(Text)
    candidate_count: Mapped[int]
    excluded_count: Mapped[int]
    exclusions: Mapped[list] = mapped_column(JSON)
    warnings: Mapped[list] = mapped_column(JSON)
    objective_difference: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    relative_objective_gap: Mapped[float | None]


class OptimizationCandidate(Base):
    __tablename__ = "optimization_candidates"
    __table_args__ = (
        Index("ix_optimization_candidates_product_id", "product_id"),
        CheckConstraint("capacity_requirement > 0", name="optimization_candidate_weight"),
        CheckConstraint(
            "forecast_model IN ('holt_winters', 'gradient_boosting')",
            name="optimization_candidate_model",
        ),
    )

    run_id: Mapped[UUID] = mapped_column(ForeignKey("optimization_runs.run_id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", deferrable=True, initially="DEFERRED"), primary_key=True,
    )
    product_name: Mapped[str] = mapped_column(Text)
    contribution: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    capacity_requirement: Mapped[int]
    forecast_model: Mapped[str | None] = mapped_column(Text)


class OptimizationResult(Base):
    __tablename__ = "optimization_results"
    __table_args__ = (
        CheckConstraint(
            "algorithm IN ('greedy', 'dynamic_programming')", name="optimization_result_algorithm",
        ),
        CheckConstraint("status = 'ok'", name="optimization_result_status"),
        CheckConstraint(
            "objective_value >= 0 AND capacity_used >= 0 AND remaining_capacity >= 0"
            " AND selected_count >= 0 AND runtime_ns >= 0",
            name="optimization_result_bounds",
        ),
        CheckConstraint(
            "(capacity_used + remaining_capacity = 0 AND capacity_utilization IS NULL)"
            " OR (capacity_used + remaining_capacity > 0 AND capacity_utilization IS NOT NULL"
            " AND capacity_utilization BETWEEN 0 AND 1)",
            name="optimization_result_utilization",
        ),
    )

    run_id: Mapped[UUID] = mapped_column(ForeignKey("optimization_runs.run_id"), primary_key=True)
    algorithm: Mapped[str] = mapped_column(Text, primary_key=True)
    objective_value: Mapped[Decimal] = mapped_column(Numeric(24, 6))
    capacity_used: Mapped[int]
    remaining_capacity: Mapped[int]
    capacity_utilization: Mapped[float | None]
    selected_count: Mapped[int]
    runtime_ns: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(Text)


class OptimizationSelection(Base):
    __tablename__ = "optimization_selections"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "algorithm"], ["optimization_results.run_id", "optimization_results.algorithm"],
        ),
        ForeignKeyConstraint(
            ["run_id", "product_id"],
            ["optimization_candidates.run_id", "optimization_candidates.product_id"],
        ),
        Index("ix_optimization_selections_candidate", "run_id", "product_id"),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    algorithm: Mapped[str] = mapped_column(Text, primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True)
