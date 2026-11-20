"""Persist immutable weekly forecasting runs and their dated predictions."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.retail import Base


class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    anchor_week: Mapped[date]
    horizon_weeks: Mapped[int]
    holdout_weeks: Mapped[int]
    settings: Mapped[dict] = mapped_column(JSON)


class ForecastProduct(Base):
    __tablename__ = "forecast_products"
    __table_args__ = (Index("ix_forecast_products_product_run", "product_id", "run_id"),)

    run_id: Mapped[UUID] = mapped_column(
        ForeignKey("forecast_runs.run_id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", deferrable=True, initially="DEFERRED"), primary_key=True
    )
    present_at_final_visit: Mapped[bool]
    observed_weeks: Mapped[int]
    usable_weeks: Mapped[int]
    zero_sales_weeks: Mapped[int]
    input_sha256: Mapped[str] = mapped_column(String(64))
    window_start: Mapped[date | None]
    window_end: Mapped[date | None]
    evaluation_train_end: Mapped[date | None]
    test_zero_weeks: Mapped[int | None]
    mase_scale: Mapped[float | None]
    preferred_model: Mapped[str | None] = mapped_column(String(24))
    comparison_reason: Mapped[str] = mapped_column(String(40))


class ForecastModel(Base):
    __tablename__ = "forecast_models"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "product_id"],
            ["forecast_products.run_id", "forecast_products.product_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("model IN ('holt_winters', 'gradient_boosting')", name="forecast_model_kind"),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(String(24), primary_key=True)
    evaluation_status: Mapped[str] = mapped_column(String(16))
    evaluation_reason: Mapped[str | None] = mapped_column(String(40))
    evaluation_config: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    mape: Mapped[float | None]
    mase: Mapped[float | None]
    future_status: Mapped[str] = mapped_column(String(16))
    future_reason: Mapped[str | None] = mapped_column(String(40))
    future_config: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))


class ForecastValue(Base):
    __tablename__ = "forecast_values"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "product_id", "model"],
            ["forecast_models.run_id", "forecast_models.product_id", "forecast_models.model"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "(kind = 'evaluation' AND actual_units IS NOT NULL AND actual_units >= 0)"
            " OR (kind = 'future' AND actual_units IS NULL)",
            name="forecast_value_kind_actual",
        ),
        CheckConstraint("predicted_units >= 0", name="forecast_value_nonnegative"),
    )

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True)
    model: Mapped[str] = mapped_column(String(24), primary_key=True)
    kind: Mapped[str] = mapped_column(String(12), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)
    predicted_units: Mapped[float]
    actual_units: Mapped[int | None]
