"""Response schemas for the core historical data API."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SalesTotals(BaseModel):
    units_sold: int
    revenue: Decimal
    gross_profit: Decimal
    units_spoiled: int
    slot_observations: int
    empty_on_arrival_count: int


class OverviewSummary(BaseModel):
    pos_id: int
    first_visit_at: datetime | None
    last_visit_at: datetime | None
    visit_count: int
    historical_product_count: int
    latest_visit_product_count: int
    empty_on_arrival_rate: float | None
    sales: SalesTotals


class WeeklySales(SalesTotals):
    week_start: date


class ProductWeeklySales(WeeklySales):
    distinct_slots: int
    average_slot_capacity: Decimal
    average_unit_price: Decimal


class ProductMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    name: str
    category: str
    manufacturer: str


class CatalogProduct(ProductMetadata):
    present_at_latest_machine_visit: bool


class ProductPage(BaseModel):
    items: list[CatalogProduct]
    page: int
    page_size: int
    total: int


class StockObservation(BaseModel):
    visit_id: int
    visited_at: datetime
    slot_count: int
    capacity: int
    arrival_stock: int
    ending_stock: int


class ProductDetail(ProductMetadata):
    sales: SalesTotals
    latest_stock_observation: StockObservation | None
    present_at_latest_machine_visit: bool
