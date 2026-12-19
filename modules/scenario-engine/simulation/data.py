"""Read the curated machine-9561 workbook into tables the simulation uses.

Column names follow the canonical names in docs/data/data-dictionary.md so a
database adapter can later return the same tables.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_WORKBOOK = REPO_ROOT / "data" / "reference" / "Otomat_9561_Veri_Seti.xlsx"

# Calibration window. Start: 17 products left the machine on 2007-12-20, the
# assortment is stable afterwards. End: from September 2008 machine sales fall
# from about 60 to under 30 units per day and visits become less frequent, so
# that period is kept out of calibration (usable as a hold-out / scenario).
DEFAULT_WINDOW_START = pd.Timestamp("2008-01-01")
DEFAULT_WINDOW_END = pd.Timestamp("2008-09-01")

_VISIT_COLUMNS = {"Ziyaret ID": "visit_id", "Ziyaret zamanı": "visited_at"}
_SLOT_COLUMNS = {
    "Ziyaret ID": "visit_id",
    "Slot ID": "slot_id",
    "Ürün ID": "product_id",
    "Slot kapasitesi": "capacity",
    "Dolum hedefi (par)": "par_level",
    "Varış stoku": "arrival_stock",
    "Ziyaret sonu stok": "end_stock",
    "Satılan (adet)": "units_sold",
    "Birim fiyat": "unit_price",
    "Birim maliyet": "unit_cost",
    "Varışta boş (1/0)": "empty_on_arrival",
    "Slotta ürün değişti (1/0)": "product_changed",
    "Kalite işareti": "quality_flags",
}
_PRODUCT_COLUMNS = {"Ürün ID": "product_id", "Ürün adı": "name", "Kategori": "category"}


@dataclass(frozen=True)
class Dataset:
    visits: pd.DataFrame  # visit_id, visited_at (sorted by time)
    slots: pd.DataFrame  # one row per visit x slot
    products: pd.DataFrame  # product_id, name, category


def load_workbook(path: Path | str = DEFAULT_WORKBOOK) -> Dataset:
    """Load visits, slot observations and the product catalog from the workbook."""
    path = Path(path)
    visits = pd.read_excel(path, sheet_name="Ziyaretler", usecols=list(_VISIT_COLUMNS))
    slots = pd.read_excel(path, sheet_name="Slot_Ziyaret", usecols=list(_SLOT_COLUMNS))
    products = pd.read_excel(path, sheet_name="Ürünler", usecols=list(_PRODUCT_COLUMNS))

    visits = visits.rename(columns=_VISIT_COLUMNS).sort_values("visited_at").reset_index(drop=True)
    slots = slots.rename(columns=_SLOT_COLUMNS)
    slots["empty_on_arrival"] = slots["empty_on_arrival"].astype(bool)
    slots["product_changed"] = slots["product_changed"].astype(bool)
    products = products.rename(columns=_PRODUCT_COLUMNS)
    return Dataset(visits=visits, slots=slots, products=products)


def service_dates(visited_at: pd.Series) -> pd.Series:
    """Business day a visit serves.

    Visits happen at night (mostly 22:00-07:00), so a visit at 23:00 Monday and
    one at 02:00 Tuesday both restock the machine before Tuesday's demand.
    """
    return (visited_at + pd.Timedelta(hours=12)).dt.normalize()


def visit_intervals(
    ds: Dataset,
    start: pd.Timestamp | None = DEFAULT_WINDOW_START,
    end: pd.Timestamp | None = DEFAULT_WINDOW_END,
) -> pd.DataFrame:
    """One row per service event: the whole demand days since the previous event.

    Visits that serve the same business day form one event (``event_id`` = its
    first visit); the source splits that night's sales across those visits.
    Columns: event_id, service_date, prev_service_date, days, weekday_days,
    weekend_days. Only intervals inside [start, end) are kept.
    """
    v = ds.visits.copy()
    v["service_date"] = service_dates(v["visited_at"])
    events = v.groupby("service_date", as_index=False).agg(event_id=("visit_id", "first"))
    events["prev_service_date"] = events["service_date"].shift()
    events = events.dropna(subset=["prev_service_date"])
    if start is not None:
        events = events[events["prev_service_date"] >= start]
    if end is not None:
        events = events[events["service_date"] <= end]
    counts = [count_days(a, b) for a, b in zip(events["prev_service_date"], events["service_date"])]
    events["weekday_days"] = [c[0] for c in counts]
    events["weekend_days"] = [c[1] for c in counts]
    events["days"] = events["weekday_days"] + events["weekend_days"]
    cols = ["event_id", "service_date", "prev_service_date", "days", "weekday_days", "weekend_days"]
    return events[cols].reset_index(drop=True)


def count_days(first: pd.Timestamp, end: pd.Timestamp) -> tuple[int, int]:
    """Whole weekday and weekend days in [first, end)."""
    days = pd.date_range(first, end - pd.Timedelta(days=1), freq="D")
    weekend = int((days.day_of_week >= 5).sum())
    return len(days) - weekend, weekend


def product_intervals(
    ds: Dataset,
    start: pd.Timestamp | None = DEFAULT_WINDOW_START,
    end: pd.Timestamp | None = DEFAULT_WINDOW_END,
) -> pd.DataFrame:
    """Units sold per product in each service interval, with a stock-out (censoring) flag.

    A product interval is censored when every slot holding the product was empty
    at the event's first visit: the product sold out, so true demand was at
    least the units sold. Slots whose product changed at the visit are dropped,
    because their interval sales may belong to the previous product.
    """
    intervals = visit_intervals(ds, start, end)
    v = ds.visits.assign(service_date=service_dates(ds.visits["visited_at"]))
    v = v.merge(intervals[["service_date", "event_id"]], on="service_date")
    slots = ds.slots[~ds.slots["product_changed"]].merge(v[["visit_id", "event_id"]], on="visit_id")
    first_visit = slots["visit_id"] == slots["event_id"]
    units = slots.groupby(["event_id", "product_id"]).agg(
        units_sold=("units_sold", "sum"), n_slots=("slot_id", "nunique")
    )
    arrival = slots[first_visit].groupby(["event_id", "product_id"]).agg(
        all_slots_empty=("empty_on_arrival", "all"), any_slot_empty=("empty_on_arrival", "any")
    )
    per_product = units.join(arrival, how="inner").reset_index()
    per_product = per_product.merge(intervals, on="event_id", how="inner")
    per_product["censored"] = per_product["all_slots_empty"]
    return per_product


def machine_configuration(
    ds: Dataset, visit_id: int | None = None, before: pd.Timestamp | None = None
) -> pd.DataFrame:
    """Slot plan observed at a visit.

    Default: the last visit before ``before`` (or the last visit overall).
    Columns: slot_id, product_id, capacity, par_level, unit_price, unit_cost.
    """
    if visit_id is None:
        visits = ds.visits if before is None else ds.visits[ds.visits["visited_at"] < before]
        visit_id = int(visits["visit_id"].iloc[-1])
    plan = ds.slots.loc[
        ds.slots["visit_id"] == visit_id,
        ["slot_id", "product_id", "capacity", "par_level", "unit_price", "unit_cost"],
    ]
    if plan.empty:
        raise ValueError(f"visit {visit_id} has no slot records")
    return plan.sort_values("slot_id", key=_slot_sort_key).reset_index(drop=True)


def product_prices(slot_plan: pd.DataFrame) -> pd.DataFrame:
    """Average unit price and cost per product across its slots in a slot plan."""
    return (
        slot_plan.groupby("product_id")
        .agg(unit_price=("unit_price", "mean"), unit_cost=("unit_cost", "mean"), n_slots=("slot_id", "nunique"),
             capacity=("capacity", "sum"))
        .reset_index()
    )


def _slot_sort_key(labels: pd.Series) -> pd.Series:
    # "T4-C10" -> 4010 so slots sort by tray then column
    parts = labels.str.extract(r"T(\d+)-C(\d+)").astype(int)
    return parts[0] * 1000 + parts[1]


def observed_weekly_units(
    ds: Dataset,
    start: pd.Timestamp | None = DEFAULT_WINDOW_START,
    end: pd.Timestamp | None = DEFAULT_WINDOW_END,
    product_ids=None,
) -> pd.Series:
    """Units sold per Monday-based week (sales assigned to the ending visit).

    The first and last weeks of the window are dropped because they are partial.
    """
    slots = ds.slots.merge(ds.visits, on="visit_id")
    if start is not None:
        slots = slots[slots["visited_at"] >= start]
    if end is not None:
        slots = slots[slots["visited_at"] < end]
    if product_ids is not None:
        slots = slots[slots["product_id"].isin(list(product_ids))]
    week = slots["visited_at"].dt.to_period("W-SUN").dt.start_time
    weekly = slots.groupby(week)["units_sold"].sum().rename("units_sold")
    return weekly.iloc[1:-1]


__all__ = [
    "DEFAULT_WINDOW_END",
    "DEFAULT_WINDOW_START",
    "DEFAULT_WORKBOOK",
    "Dataset",
    "load_workbook",
    "machine_configuration",
    "observed_weekly_units",
    "product_intervals",
    "product_prices",
    "count_days",
    "service_dates",
    "visit_intervals",
]
