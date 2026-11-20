"""Canonical PostgreSQL model for the curated single-machine dataset."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    product_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(Text)
    manufacturer: Mapped[str] = mapped_column(Text)


class Visit(Base):
    __tablename__ = "visits"
    __table_args__ = (Index("ix_visits_visited_at", "visited_at", "visit_id"),)

    visit_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    pos_id: Mapped[int]
    visited_at: Mapped[datetime]
    elapsed_days: Mapped[int]
    reported_sellouts: Mapped[int]
    reported_units_sold: Mapped[int]
    reported_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 4))


class SlotVisit(Base):
    __tablename__ = "slot_visits"
    __table_args__ = (Index("ix_slot_visits_product_visit", "product_id", "visit_id"),)

    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.visit_id"), primary_key=True)
    slot_id: Mapped[str] = mapped_column(Text, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.product_id"))
    tray_number: Mapped[int]
    column_number: Mapped[int]
    capacity: Mapped[int]
    par_level: Mapped[int]
    arrival_stock: Mapped[int]
    counted_arrival_stock: Mapped[int]
    units_added: Mapped[int]
    units_removed: Mapped[int]
    units_spoiled: Mapped[int]
    ending_stock: Mapped[int]
    units_sold: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    empty_on_arrival: Mapped[bool]
    product_changed: Mapped[bool]
    quality_flags: Mapped[str | None] = mapped_column(Text)


class WeeklyProductSale(Base):
    __tablename__ = "weekly_product_sales"

    product_id: Mapped[int] = mapped_column(ForeignKey("products.product_id"), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)
    units_sold: Mapped[int]
    revenue: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    gross_profit: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    units_spoiled: Mapped[int]
    slot_observations: Mapped[int]
    empty_on_arrival_count: Mapped[int]
    distinct_slots: Mapped[int]
    average_slot_capacity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    average_unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
