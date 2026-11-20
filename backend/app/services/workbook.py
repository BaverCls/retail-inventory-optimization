"""Read the immutable vending workbook and normalize its named source columns."""

import re
from collections.abc import Callable, Iterator
from datetime import datetime, time
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

DEFAULT_SOURCE = Path("data/reference/Otomat_9561_Veri_Seti.xlsx")
POS_ID = 9561

PRODUCTS = "Ürünler"
VISITS = "Ziyaretler"
SLOTS = "Slot_Ziyaret"
WEEKLY = "Haftalık_Satış"
WEEKLY_TOTAL = "Haftalık_Toplam"
SOURCE = "Kaynak"


class WorkbookError(ValueError):
    """A workbook row or relationship cannot be imported safely."""


def integer(value):
    if type(value) is not int or value < 0 or value > 2**31 - 1:
        raise ValueError("expected a nonnegative integer")
    return value


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty text")
    return value.strip()


def timestamp(value):
    if not isinstance(value, datetime) or value.tzinfo is not None:
        raise ValueError("expected an Excel timestamp without a timezone")
    return value


def week_date(value):
    instant = timestamp(value)
    if instant.time() != time() or instant.weekday() != 0:
        raise ValueError("expected a Monday date")
    return instant.date()


def decimal(value):
    if type(value) not in (int, float):
        raise ValueError("expected an Excel number")
    result = Decimal(str(value))
    if not result.is_finite() or abs(result) >= 10**14 or result != round(result, 4):
        raise ValueError("number exceeds NUMERIC(18,4) precision")
    return result


def boolean(value):
    if type(value) is not int or value not in (0, 1):
        raise ValueError("expected an Excel 0/1 flag")
    return bool(value)


def optional_label(value):
    return None if value is None else label(value)


Fields = dict[str, tuple[str, Callable]]
PRODUCT_FIELDS: Fields = {
    "product_id": ("Ürün ID", integer),
    "name": ("Ürün adı", label),
    "category": ("Kategori", label),
    "manufacturer": ("Üretici", label),
}
VISIT_FIELDS: Fields = {
    "visit_id": ("Ziyaret ID", integer),
    "visited_at": ("Ziyaret zamanı", timestamp),
    "elapsed_days": ("Önceki ziyaretten gün", integer),
    "reported_sellouts": ("Raporlanan tükenen ürün", integer),
    "reported_units_sold": ("Toplam satış (adet)", integer),
    "reported_revenue": ("Toplam ciro", decimal),
}
SALES_FIELDS: Fields = {
    "units_sold": ("Satılan (adet)", integer),
    "revenue": ("Ciro", decimal),
    "gross_profit": ("Brüt kâr", decimal),
}
SLOT_FIELDS: Fields = {
    "visit_id": ("Ziyaret ID", integer),
    "visited_at": ("Ziyaret zamanı", timestamp),
    "slot_id": ("Slot ID", label),
    "tray_number": ("Raf sırası", integer),
    "column_number": ("Kolon", integer),
    "product_id": ("Ürün ID", integer),
    "capacity": ("Slot kapasitesi", integer),
    "par_level": ("Dolum hedefi (par)", integer),
    "arrival_stock": ("Varış stoku", integer),
    "counted_arrival_stock": ("Varışta sayılan stok", integer),
    "units_added": ("Eklenen", integer),
    "units_removed": ("Çıkarılan", integer),
    "units_spoiled": ("Bozulan", integer),
    "ending_stock": ("Ziyaret sonu stok", integer),
    "unit_price": ("Birim fiyat", decimal),
    "unit_cost": ("Birim maliyet", decimal),
    "empty_on_arrival": ("Varışta boş (1/0)", boolean),
    "product_changed": ("Slotta ürün değişti (1/0)", boolean),
    "quality_flags": ("Kalite işareti", optional_label),
    **SALES_FIELDS,
}
WEEKLY_FIELDS: Fields = {
    "week_start": ("Hafta başı (Pzt)", week_date),
    "product_id": ("Ürün ID", integer),
    **SALES_FIELDS,
    "units_spoiled": ("Bozulan", integer),
    "slot_observations": ("Slot-ziyaret sayısı", integer),
    "empty_on_arrival_count": ("Varışta boş sayısı", integer),
    "distinct_slots": ("Kullanılan slot", integer),
    "average_slot_capacity": ("Ort. slot kapasitesi", decimal),
    "average_unit_price": ("Ort. fiyat", decimal),
}
WEEKLY_TOTAL_FIELDS: Fields = {
    "week_start": ("Hafta başı", week_date),
    **SALES_FIELDS,
    "empty_on_arrival_count": ("Varışta boş slot sayısı", integer),
}

Workbook = dict[str, list[tuple]]


def read_workbook(path: Path) -> Workbook:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        return {sheet.title: list(sheet.values) for sheet in workbook.worksheets}
    finally:
        workbook.close()


def machine_id(workbook: Workbook) -> int:
    rows = workbook.get(SOURCE, [])
    declarations = [row[1] for row in rows if row[0] == "Seçilen makine"]
    match = (
        re.match(r"pos_id\s*=\s*(\d+)\b", declarations[0])
        if len(declarations) == 1 and isinstance(declarations[0], str)
        else None
    )
    if not match or int(match.group(1)) != POS_ID:
        raise WorkbookError(f"{SOURCE}: expected the declared pos_id {POS_ID}")
    return POS_ID


def table_rows(
    workbook: Workbook, name: str, fields: Fields
) -> Iterator[tuple[int, dict]]:
    rows = workbook.get(name)
    if not rows:
        raise WorkbookError(f"Missing sheet or header: {name}")
    header = rows[0]
    indices = {}
    for field, (column, _) in fields.items():
        if header.count(column) != 1:
            raise WorkbookError(f"{name}: expected one column named {column!r}")
        indices[field] = header.index(column)

    found = False
    for line, row in enumerate(rows[1:], 2):
        if all(value is None for value in row):
            continue
        found = True
        record = {}
        for field, (column, convert) in fields.items():
            try:
                record[field] = convert(row[indices[field]])
            except ValueError as exc:
                raise WorkbookError(f"{name} row {line}, {column}: {exc}") from exc
        yield line, record
    if not found:
        raise WorkbookError(f"{name}: no data rows")
