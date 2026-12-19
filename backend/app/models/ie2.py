from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Double, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.retail import Base


class IE2Run(Base):
    __tablename__ = "ie2_runs"

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    forecast_run_id: Mapped[UUID] = mapped_column(ForeignKey("report4_runs.run_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_sha256: Mapped[str] = mapped_column(Text, unique=True)
    payload: Mapped[dict] = mapped_column(JSON)


class IE2ProductDiagnostic(Base):
    __tablename__ = "ie2_product_diagnostics"

    run_id: Mapped[UUID] = mapped_column(ForeignKey("ie2_runs.run_id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", deferrable=True, initially="DEFERRED"),
        primary_key=True, autoincrement=False,
    )
    abc_class: Mapped[str] = mapped_column(Text)
    abc_class_test_period: Mapped[str] = mapped_column(Text)
    units_sold: Mapped[int]
    units_per_visit: Mapped[float] = mapped_column(Double)
    gross_profit: Mapped[float] = mapped_column(Double)
    gross_profit_share: Mapped[float] = mapped_column(Double)
    longest_zero_sale_weeks: Mapped[int]
    weeks_of_cover: Mapped[float | None] = mapped_column(Double)
    slow_moving: Mapped[bool]
    dead_stock: Mapped[bool]
    dead_units_end: Mapped[float] = mapped_column(Double)
    dead_value_end: Mapped[float] = mapped_column(Double)
