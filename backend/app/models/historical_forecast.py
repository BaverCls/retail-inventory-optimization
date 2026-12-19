"""The historical Report 4 protocol has independent run and result identities."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.retail import Base, Product


class Report4Run(Base):
    __tablename__ = "report4_runs"

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    protocol: Mapped[str] = mapped_column(Text)
    pos_id: Mapped[int]
    evaluation_start: Mapped[date]
    evaluation_end: Mapped[date]
    planning_origin: Mapped[date]
    planning_horizon: Mapped[int]
    planning_visit_id: Mapped[int]
    planning_visited_at: Mapped[datetime]
    planned_visits_per_week: Mapped[float]
    observed_slot_count: Mapped[int]
    canonical_sha256: Mapped[str] = mapped_column(Text)
    settings: Mapped[dict] = mapped_column(JSON)
    coverage: Mapped[dict] = mapped_column(JSON)
    operator_baseline: Mapped[dict] = mapped_column(JSON)


class Report4Product(Base):
    __tablename__ = "report4_products"

    run_id: Mapped[UUID] = mapped_column(ForeignKey(Report4Run.run_id, ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey(Product.product_id, deferrable=True, initially="DEFERRED"), primary_key=True,
    )
    product_name: Mapped[str] = mapped_column(Text)
    first_observed_week: Mapped[date | None]
    last_observed_week: Mapped[date | None]
    initial_training_weeks: Mapped[int]
    observed_test_weeks: Mapped[int]
    evaluation_eligible: Mapped[bool]
    exclusion_reason: Mapped[str | None] = mapped_column(Text)
    abc_retrospective: Mapped[str | None] = mapped_column(Text)
    abc_training: Mapped[str | None] = mapped_column(Text)
    mase_scale: Mapped[float | None]
    zero_share_train: Mapped[float | None]
    intermittent: Mapped[bool | None]
    stockout_flagged_training_week_share: Mapped[float | None]
    planning_candidate: Mapped[bool]
    planning_status: Mapped[str] = mapped_column(Text)
    planning_reason: Mapped[str | None] = mapped_column(Text)
    requested_method: Mapped[str | None] = mapped_column(Text)
    actual_method: Mapped[str | None] = mapped_column(Text)
    forecast_week: Mapped[float | None]
    forecast_total: Mapped[float | None]
    sigma_week: Mapped[float | None]
    residual_count: Mapped[int | None]
    slots_observed: Mapped[int | None]
    slot_capacity: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    unit_margin: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    slot_observations_pre8: Mapped[int | None]
    empty_slot_observations_pre8: Mapped[int | None]


class Report4Evaluation(Base):
    __tablename__ = "report4_evaluations"
    __table_args__ = (
        ForeignKeyConstraint(
            ("run_id", "product_id"), ("report4_products.run_id", "report4_products.product_id"),
            ondelete="CASCADE",
        ),
        CheckConstraint("horizon IN (1, 4)", name="ck_report4_evaluation_horizon"),
        CheckConstraint("origin_week < target_week", name="ck_report4_evaluation_origin"),
        CheckConstraint(
            "(status IN ('ok', 'fallback') AND predicted_units IS NOT NULL AND predicted_units >= 0) OR "
            "(status IN ('failed', 'ineligible') AND predicted_units IS NULL)",
            name="ck_report4_evaluation_outcome",
        ),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    horizon: Mapped[int] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(Text, primary_key=True)
    target_week: Mapped[date] = mapped_column(primary_key=True)
    origin_week: Mapped[date]
    actual_units: Mapped[int]
    predicted_units: Mapped[float | None]
    status: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    actual_method: Mapped[str | None] = mapped_column(Text)
    holt_variant: Mapped[str | None] = mapped_column(Text)
    stockout_flagged: Mapped[bool]
    training_weeks: Mapped[int]


class Report4Metric(Base):
    __tablename__ = "report4_metrics"

    run_id: Mapped[UUID] = mapped_column(ForeignKey(Report4Run.run_id, ondelete="CASCADE"), primary_key=True)
    horizon: Mapped[int] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(Text, primary_key=True)
    scope: Mapped[str] = mapped_column(Text, primary_key=True)
    group_key: Mapped[str] = mapped_column(Text, primary_key=True)
    metrics: Mapped[dict] = mapped_column(JSON)


class Report4PlanningValue(Base):
    __tablename__ = "report4_planning_values"
    __table_args__ = (
        ForeignKeyConstraint(
            ("run_id", "product_id"), ("report4_products.run_id", "report4_products.product_id"),
            ondelete="CASCADE",
        ),
        CheckConstraint("predicted_units >= 0", name="ck_report4_planning_prediction"),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    target_week: Mapped[date] = mapped_column(primary_key=True)
    predicted_units: Mapped[float]
