"""Read the simulation inputs from the project PostgreSQL database.

The tables are the ones CENG-1 creates in Alembic revision ``0001_retail_dataset``
(``products``, ``visits``, ``slot_visits``; see docs/database/schema.md). The
adapter returns the same :class:`simulation.data.Dataset` as the workbook
reader, so every other module works unchanged with either source.

Access is read-only: on PostgreSQL the transaction is set to READ ONLY and the
adapter only runs SELECT statements. The connection URL comes from the
``DATABASE_URL`` environment variable (see .env.example); it is never stored in
the code or in result files.

Check a database against the workbook (from modules/scenario-engine)::

    python -m simulation.database
"""

from __future__ import annotations

import os

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from simulation import data

POS_ID = 9561

_VISITS_SQL = """
SELECT visit_id, visited_at
FROM visits
WHERE pos_id = :pos_id
ORDER BY visited_at, visit_id
"""

_SLOTS_SQL = """
SELECT s.visit_id, s.slot_id, s.product_id, s.capacity, s.par_level, s.arrival_stock,
       s.ending_stock AS end_stock, s.units_sold, s.unit_price, s.unit_cost,
       s.empty_on_arrival, s.product_changed, s.quality_flags
FROM slot_visits AS s
JOIN visits AS v ON v.visit_id = s.visit_id
WHERE v.pos_id = :pos_id
ORDER BY s.visit_id, s.slot_id
"""

_PRODUCTS_SQL = "SELECT product_id, name, category FROM products ORDER BY product_id"

_INT_COLUMNS = ["visit_id", "product_id", "capacity", "par_level", "arrival_stock", "end_stock", "units_sold"]


def engine_from_env(var: str = "DATABASE_URL") -> Engine:
    """SQLAlchemy engine for the URL in the environment variable ``var``."""
    url = os.environ.get(var)
    if not url:
        raise RuntimeError(f"set {var} to the project database URL (see .env.example)")
    return create_engine(url)


def load_database(engine: Engine | None = None, pos_id: int = POS_ID) -> data.Dataset:
    """Load visits, slot observations and products for machine ``pos_id``."""
    engine = engine or engine_from_env()
    with engine.connect() as conn:
        if conn.dialect.name == "postgresql":
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        visits = pd.read_sql(text(_VISITS_SQL), conn, params={"pos_id": pos_id})
        slots = pd.read_sql(text(_SLOTS_SQL), conn, params={"pos_id": pos_id})
        products = pd.read_sql(text(_PRODUCTS_SQL), conn)
        conn.rollback()
    if visits.empty:
        raise ValueError(f"no visits for pos_id {pos_id}")

    visits["visit_id"] = visits["visit_id"].astype("int64")
    visits["visited_at"] = pd.to_datetime(visits["visited_at"])
    for col in _INT_COLUMNS:
        slots[col] = slots[col].astype("int64")
    slots["slot_id"] = slots["slot_id"].astype(str)
    for col in ("unit_price", "unit_cost"):
        slots[col] = slots[col].astype(float)  # NUMERIC(18, 4) arrives as Decimal
    for col in ("empty_on_arrival", "product_changed"):
        slots[col] = slots[col].astype(bool)
    products["product_id"] = products["product_id"].astype("int64")
    return data.Dataset(visits=visits.reset_index(drop=True), slots=slots, products=products)


def compare(db: data.Dataset, ref: data.Dataset) -> pd.DataFrame:
    """Row counts and column totals of two datasets, side by side (for a load check)."""
    rows = [
        ("visits", len(db.visits), len(ref.visits)),
        ("slot rows", len(db.slots), len(ref.slots)),
        ("products", len(db.products), len(ref.products)),
        ("first visit", db.visits["visited_at"].min(), ref.visits["visited_at"].min()),
        ("last visit", db.visits["visited_at"].max(), ref.visits["visited_at"].max()),
    ]
    for col in ("units_sold", "arrival_stock", "end_stock", "capacity"):
        rows.append((f"sum of {col}", int(db.slots[col].sum()), int(ref.slots[col].sum())))
    rows.append(("revenue", round(float((db.slots["units_sold"] * db.slots["unit_price"]).sum()), 2),
                 round(float((ref.slots["units_sold"] * ref.slots["unit_price"]).sum()), 2)))
    out = pd.DataFrame(rows, columns=["check", "database", "workbook"])
    out["match"] = out["database"] == out["workbook"]
    return out


if __name__ == "__main__":
    table = compare(load_database(), data.load_workbook())
    print(table.to_string(index=False))
    raise SystemExit(0 if table["match"].all() else 1)
