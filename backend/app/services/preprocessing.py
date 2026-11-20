"""Prepare canonical data and reconcile derived results against workbook controls."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.services.workbook import (
    PRODUCTS,
    PRODUCT_FIELDS,
    SALES_FIELDS,
    SLOTS,
    SLOT_FIELDS,
    VISITS,
    VISIT_FIELDS,
    WEEKLY,
    WEEKLY_FIELDS,
    WEEKLY_TOTAL,
    WEEKLY_TOTAL_FIELDS,
    Workbook,
    WorkbookError,
    machine_id,
    table_rows,
)


@dataclass
class Dataset:
    products: list[dict]
    visits: list[dict]
    slot_visits: list[dict]
    weekly_product_sales: list[dict]
    source_counts: dict[str, int]
    flag_counts: dict[str, int]

    @property
    def tables(self) -> dict[str, list[dict]]:
        return {
            "products": self.products,
            "visits": self.visits,
            "slot_visits": self.slot_visits,
            "weekly_product_sales": self.weekly_product_sales,
        }

    def summary(self) -> dict:
        return {
            "pos_id": self.visits[0]["pos_id"],
            "source_counts": self.source_counts,
            "canonical_counts": {name: len(rows) for name, rows in self.tables.items()},
            "first_visit": min(row["visited_at"] for row in self.visits).isoformat(),
            "last_visit": max(row["visited_at"] for row in self.visits).isoformat(),
            "flagged_slot_observations": sum(bool(row["quality_flags"]) for row in self.slot_visits),
            "quality_flags": self.flag_counts,
            "keys_and_references": "validated",
            "weekly_product_and_machine_controls": "matched",
        }


def indexed_rows(workbook, sheet, fields, *keys):
    records = {}
    for line, row in table_rows(workbook, sheet, fields):
        key = tuple(row[field] for field in keys)
        if key in records:
            raise WorkbookError(f"{sheet} row {line}: duplicate key {key}")
        records[key] = row
    return records


def reconcile(sheet, expected, actual):
    if expected.keys() != actual.keys():
        missing = len(expected.keys() - actual.keys())
        extra = len(actual.keys() - expected.keys())
        raise WorkbookError(f"{sheet}: generated keys differ ({missing} missing, {extra} extra)")
    for key, row in expected.items():
        for field, value in row.items():
            if value != actual[key][field]:
                raise WorkbookError(f"{sheet} key {key}: generated {field} disagrees with workbook")


def aggregate_weekly(groups):
    weekly = {}
    for (week, product_id), observations in sorted(groups.items()):
        quantity = len(observations)
        weekly[week, product_id] = {
            "week_start": week,
            "product_id": product_id,
            **{field: sum(row[field] for row in observations) for field in SALES_FIELDS},
            "units_spoiled": sum(row["units_spoiled"] for row in observations),
            "slot_observations": quantity,
            "empty_on_arrival_count": sum(row["empty_on_arrival"] for row in observations),
            "distinct_slots": len({row["slot_id"] for row in observations}),
            "average_slot_capacity": mean(observations, "capacity"),
            "average_unit_price": mean(observations, "unit_price"),
        }
    return weekly


def mean(rows, field):
    return (sum(Decimal(row[field]) for row in rows) / len(rows)).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )


def prepare_dataset(workbook: Workbook) -> Dataset:
    pos_id = machine_id(workbook)
    products = indexed_rows(workbook, PRODUCTS, PRODUCT_FIELDS, "product_id")
    visits = indexed_rows(workbook, VISITS, VISIT_FIELDS, "visit_id")
    slots = indexed_rows(workbook, SLOTS, SLOT_FIELDS, "visit_id", "slot_id")
    expected_weekly = indexed_rows(workbook, WEEKLY, WEEKLY_FIELDS, "week_start", "product_id")
    expected_totals = indexed_rows(workbook, WEEKLY_TOTAL, WEEKLY_TOTAL_FIELDS, "week_start")

    week_groups = defaultdict(list)
    flags = Counter()
    slot_records = []
    for (visit_id, slot_id), row in slots.items():
        context = f"{SLOTS} key ({visit_id}, {slot_id})"
        visit = visits.get((visit_id,))
        if visit is None or row["visited_at"] != visit["visited_at"]:
            raise WorkbookError(f"{context}: visit reference or timestamp does not match")
        if (row["product_id"],) not in products:
            raise WorkbookError(f"{context}: unknown product {row['product_id']}")
        if slot_id != f"T{row['tray_number']}-C{row['column_number']}":
            raise WorkbookError(f"{context}: slot ID disagrees with recorded position")

        units, price, cost = row["units_sold"], row["unit_price"], row["unit_cost"]
        revenue, gross_profit = units * price, units * (price - cost)
        if row["revenue"] != revenue or row["gross_profit"] != gross_profit:
            raise WorkbookError(f"{context}: cached revenue or gross-profit formula disagrees")
        row.update(revenue=revenue, gross_profit=gross_profit)
        if row["quality_flags"]:
            flags.update(row["quality_flags"].split(";"))
        day = visit["visited_at"].date()
        week = day - timedelta(days=day.weekday())
        week_groups[week, row["product_id"]].append(row)
        slot_records.append({
            key: value for key, value in row.items()
            if key not in ("visited_at", "revenue", "gross_profit")
        })

    weekly = aggregate_weekly(week_groups)
    reconcile(WEEKLY, expected_weekly, weekly)
    weekly_totals = {}
    for row in weekly.values():
        week = row["week_start"]
        total = weekly_totals.setdefault((week,), {"week_start": week})
        for key in (*SALES_FIELDS, "empty_on_arrival_count"):
            total[key] = total.get(key, 0) + row[key]
    reconcile(WEEKLY_TOTAL, expected_totals, weekly_totals)
    return Dataset(
        products=list(products.values()),
        visits=[dict(row, pos_id=pos_id) for row in visits.values()],
        slot_visits=slot_records,
        weekly_product_sales=list(weekly.values()),
        source_counts={
            PRODUCTS: len(products),
            VISITS: len(visits),
            SLOTS: len(slots),
            WEEKLY: len(expected_weekly),
            WEEKLY_TOTAL: len(expected_totals),
        },
        flag_counts=dict(sorted(flags.items())),
    )
