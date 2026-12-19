"""Database adapter: an in-memory SQLite copy of the CENG-1 schema (revision 0001 columns)."""

from decimal import Decimal

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from simulation import data, database

SCHEMA = [
    "CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, "
    "manufacturer TEXT NOT NULL)",
    "CREATE TABLE visits (visit_id INTEGER PRIMARY KEY, pos_id INTEGER NOT NULL, visited_at TIMESTAMP NOT NULL, "
    "elapsed_days INTEGER NOT NULL, reported_sellouts INTEGER NOT NULL, reported_units_sold INTEGER NOT NULL, "
    "reported_revenue NUMERIC(18, 4) NOT NULL)",
    "CREATE TABLE slot_visits (visit_id INTEGER NOT NULL, slot_id TEXT NOT NULL, product_id INTEGER NOT NULL, "
    "tray_number INTEGER NOT NULL, column_number INTEGER NOT NULL, capacity INTEGER NOT NULL, "
    "par_level INTEGER NOT NULL, arrival_stock INTEGER NOT NULL, counted_arrival_stock INTEGER NOT NULL, "
    "units_added INTEGER NOT NULL, units_removed INTEGER NOT NULL, units_spoiled INTEGER NOT NULL, "
    "ending_stock INTEGER NOT NULL, units_sold INTEGER NOT NULL, unit_price NUMERIC(18, 4) NOT NULL, "
    "unit_cost NUMERIC(18, 4) NOT NULL, empty_on_arrival BOOLEAN NOT NULL, product_changed BOOLEAN NOT NULL, "
    "quality_flags TEXT, PRIMARY KEY (visit_id, slot_id))",
]


@pytest.fixture()
def engine():
    eng = create_engine("sqlite://")
    with eng.begin() as c:
        for stmt in SCHEMA:
            c.execute(text(stmt))
        c.execute(text("INSERT INTO products VALUES (1, 'Chips', 'Salty', 'M1'), (2, 'Bar', 'Candy', 'M2')"))
        # three visits of machine 9561 (stored out of time order) and one of another machine
        c.execute(text(
            "INSERT INTO visits VALUES (11, 9561, '2008-01-08 23:00:00', 1, 0, 5, 3.5), "
            "(12, 9561, '2008-01-09 23:30:00', 1, 0, 7, 5.0), "
            "(10, 9561, '2008-01-07 23:00:00', 1, 0, 4, 3.0), (99, 1234, '2008-01-07 22:00:00', 1, 0, 1, 1.0)"
        ))
        rows = [
            (10, "T1-C1", 1, 12, 12, 3, 12, 4, 0.75, 0.30, False, False, None),
            (10, "T1-C2", 2, 10, 10, 0, 10, 6, 0.80, 0.35, True, False, None),
            (11, "T1-C1", 1, 12, 12, 8, 12, 4, 0.75, 0.30, False, False, "imputed"),
            (11, "T1-C2", 2, 10, 10, 9, 10, 1, 0.80, 0.35, False, True, None),
            (12, "T1-C1", 1, 12, 12, 7, 12, 5, 0.75, 0.30, False, False, None),
            (12, "T1-C2", 2, 10, 10, 8, 10, 2, 0.80, 0.35, False, False, None),
            (99, "T1-C1", 1, 12, 12, 1, 12, 11, 0.75, 0.30, False, False, None),
        ]
        for r in rows:
            c.execute(text(
                "INSERT INTO slot_visits VALUES (:v, :s, :p, 1, 1, :cap, :par, :arr, :arr, 0, 0, 0, :end, :sold, "
                ":price, :cost, :empty, :changed, :qa)"),
                dict(zip(["v", "s", "p", "cap", "par", "arr", "end", "sold", "price", "cost", "empty", "changed", "qa"],
                         r[:8] + (str(Decimal(str(r[8]))), str(Decimal(str(r[9])))) + r[10:])))
    return eng


def test_database_rows_map_to_the_workbook_tables(engine):
    ds = database.load_database(engine)
    assert ds.visits["visit_id"].tolist() == [10, 11, 12]  # only machine 9561, in time order
    assert ds.visits["visited_at"].dtype.kind == "M"
    assert len(ds.slots) == 6 and set(ds.slots["visit_id"]) == {10, 11, 12}
    row = ds.slots.set_index(["visit_id", "slot_id"]).loc[(11, "T1-C2")]
    assert row["end_stock"] == 10 and row["units_sold"] == 1 and bool(row["product_changed"])
    assert ds.slots["unit_price"].dtype == float and ds.slots["empty_on_arrival"].dtype == bool
    assert ds.products.columns.tolist() == ["product_id", "name", "category"]


def test_database_dataset_works_with_the_simulation_tables(engine):
    ds = database.load_database(engine)
    plan = data.machine_configuration(ds)
    assert plan["slot_id"].tolist() == ["T1-C1", "T1-C2"] and plan["capacity"].tolist() == [12, 10]
    pi = data.product_intervals(ds, start=pd.Timestamp("2008-01-01"), end=pd.Timestamp("2008-02-01"))
    assert set(pi["product_id"]) <= {1, 2}


def test_unknown_machine_is_rejected(engine):
    with pytest.raises(ValueError):
        database.load_database(engine, pos_id=1)
