"""Focused checks using the real reference workbook and an isolated SQL store."""

from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.main import app
from app.models.retail import Base, Product, SlotVisit, Visit
from app.services.ingestion import DatabaseLoadError, load_dataset
from app.services.preprocessing import prepare_dataset
from app.services.workbook import (
    DEFAULT_SOURCE, PRODUCTS, SLOTS, VISITS, WEEKLY, WorkbookError, read_workbook,
)


@pytest.fixture(scope="module")
def workbook():
    return read_workbook(Path(__file__).resolve().parents[2] / DEFAULT_SOURCE)


@pytest.fixture(scope="module")
def dataset(workbook):
    return prepare_dataset(workbook)


@pytest.fixture(scope="module")
def engine(tmp_path_factory, dataset):
    path = tmp_path_factory.mktemp("retail") / "data.sqlite"
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    load_dataset(engine, dataset)
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    def session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_session)


def test_preparation_matches_the_reference_controls(dataset, workbook):
    summary = dataset.summary()
    assert summary["pos_id"] == 9561
    assert summary["canonical_counts"] == dict(zip(dataset.tables, [
        len(workbook[sheet]) - 1 for sheet in (PRODUCTS, VISITS, SLOTS, WEEKLY)
    ]))
    assert sum(row["units_sold"] for row in dataset.weekly_product_sales) == 78047
    assert summary["flagged_slot_observations"] == 409
    assert "inventory_mismatch" in summary["quality_flags"]


def test_invalid_header_identifies_sheet_and_expected_column(workbook):
    header, *rows = workbook[PRODUCTS]
    invalid = workbook | {PRODUCTS: [("Unexpected header", *header[1:]), *rows]}
    with pytest.raises(WorkbookError, match="Ürünler.*Ürün ID"):
        prepare_dataset(invalid)


def test_orphan_slot_fails_validation(workbook):
    header, first, *remaining = workbook[SLOTS]
    index = header.index("Ürün ID")
    orphan = (*first[:index], 0, *first[index + 1:])
    invalid = workbook | {SLOTS: [header, orphan, *remaining]}
    with pytest.raises(WorkbookError, match="Slot_Ziyaret.*unknown product 0"):
        prepare_dataset(invalid)


def test_repeated_import_keeps_counts_and_database_rejects_duplicate_keys(engine, dataset):
    expected = dataset.summary()["canonical_counts"]
    assert load_dataset(engine, dataset) == expected
    assert load_dataset(engine, dataset) == expected
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(insert(Product), dataset.products[0])


def test_failed_import_rolls_back_existing_snapshot(engine, dataset):
    invalid = replace(dataset, slot_visits=[dict(dataset.slot_visits[0], visit_id=0)])
    with pytest.raises(IntegrityError):
        load_dataset(engine, invalid)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(SlotVisit)) == len(dataset.slot_visits)


def test_replace_refuses_to_overwrite_a_different_machine(dataset):
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(insert(Visit), dict(dataset.visits[0], pos_id=1))
        with pytest.raises(DatabaseLoadError, match="different machine"):
            load_dataset(engine, dataset)
        with engine.connect() as connection:
            assert connection.scalar(select(Visit.pos_id)) == 1
    finally:
        engine.dispose()


def test_overview_uses_curated_slot_sales_and_matches_weekly_trend(client):
    response = client.get("/api/v1/overview")
    assert response.status_code == 200
    overview = response.json()
    assert overview["first_visit_at"] == "2006-01-03T00:16:00"
    assert overview["historical_product_count"] == 49
    assert overview["latest_visit_product_count"] == 25
    assert overview["sales"]["units_sold"] == 78047
    assert Decimal(overview["sales"]["gross_profit"]) == Decimal("40083.6811")
    assert overview["empty_on_arrival_rate"] == pytest.approx(1946 / 26333)

    trend = client.get("/api/v1/overview/weekly-sales")
    assert trend.status_code == 200
    rows = trend.json()
    weeks = [row["week_start"] for row in rows]
    assert weeks == sorted(set(weeks))
    assert sum(row["units_sold"] for row in rows) == overview["sales"]["units_sold"]


def test_machine_snapshot_lists_final_slots_and_largest_assortment_change(client, dataset):
    snapshot = client.get("/api/v1/overview/machine").json()
    source = {s["slot_id"]: s for s in dataset.slot_visits if s["visit_id"] == snapshot["visit_id"]}
    assert snapshot["visited_at"] == "2009-02-20T06:41:00"
    assert len(snapshot["slots"]) == len(source) == 32
    positions = [(slot["tray_number"], slot["column_number"]) for slot in snapshot["slots"]]
    assert positions == sorted(positions)
    for slot in snapshot["slots"]:
        for field in ("product_id", "capacity", "arrival_stock", "ending_stock"):
            assert slot[field] == source[slot["slot_id"]][field]

    products, slots = {}, {}
    for row in dataset.slot_visits:
        products.setdefault(row["visit_id"], set()).add(row["product_id"])
        slots[row["visit_id"]] = slots.get(row["visit_id"], 0) + 1
    visits = sorted(dataset.visits, key=lambda row: (row["visited_at"], row["visit_id"]))
    visits = [(row["visited_at"], row["visit_id"]) for row in visits]
    changes = [
        (len(products[new] - products[old]), len(products[old] - products[new]), at, slots[old], slots[new])
        for (_, old), (at, new) in zip(visits, visits[1:])
    ]
    added, removed, at, before, after = max(changes, key=lambda change: change[0] + change[1])
    assert snapshot["largest_assortment_change"] == {
        "visited_at": at.isoformat(), "products_added": added, "products_removed": removed,
        "slots_before": before, "slots_after": after,
    }


def test_product_performance_matches_detail_and_weekly_sales(client):
    result = client.get("/api/v1/overview/products").json()
    products = {item["product_id"]: item for item in result["items"]}
    assert len(products) == 49
    assert result["weeks"] == sorted(set(result["weeks"]))
    assert sum(item["sales"]["units_sold"] for item in products.values()) == 78047
    for product_id in (563, 6472):
        item = products[product_id]
        detail = client.get(f"/api/v1/products/{product_id}").json()
        assert item["sales"] == detail["sales"]
        assert item["present_at_latest_machine_visit"] == detail["present_at_latest_machine_visit"]
        weekly = client.get(f"/api/v1/products/{product_id}/weekly-sales").json()
        recorded = {w: u for w, u in zip(result["weeks"], item["weekly_units"], strict=True) if u is not None}
        assert recorded == {row["week_start"]: row["units_sold"] for row in weekly}


def test_products_filter_and_paginate(client):
    response = client.get("/api/v1/products", params={"search": "M&M", "category": "chocolate", "page_size": 1})
    assert response.status_code == 200
    first = response.json()
    assert first["total"] == 2
    assert len(first["items"]) == 1
    second = client.get("/api/v1/products?search=M%26M&category=Chocolate&page_size=1&page=2").json()
    assert second["items"][0]["product_id"] != first["items"][0]["product_id"]
    assert client.get("/api/v1/products?page_size=0").status_code == 422


def test_product_detail_does_not_treat_old_stock_as_current(client):
    response = client.get("/api/v1/products/563")
    assert response.status_code == 200
    product = response.json()
    assert product["name"] == "Cheeto LSS"
    assert product["sales"]["units_sold"] == 4137
    assert product["present_at_latest_machine_visit"] is False
    stock = product["latest_stock_observation"]
    assert stock["visited_at"].startswith("2007-12-20")
    assert stock["capacity"] > 0
    assert stock["slot_count"] >= 1


def test_catalog_reports_presence_at_final_visit(client):
    response = client.get("/api/v1/products", params={"page_size": 100})
    assert response.status_code == 200
    products = {item["product_id"]: item for item in response.json()["items"]}
    assert sum(item["present_at_latest_machine_visit"] for item in products.values()) == 25
    assert {item["present_at_latest_machine_visit"] for item in products.values()} == {True, False}
    for product_id in (563, 6472):
        detail = client.get(f"/api/v1/products/{product_id}").json()
        assert products[product_id]["present_at_latest_machine_visit"] == detail["present_at_latest_machine_visit"]


def test_product_340_stock_preserves_the_same_visit_and_slot_anomaly(client, dataset):
    source_rows = [s for s in dataset.slot_visits if s["product_id"] == 340 and s["visit_id"] == 931854]
    assert len(source_rows) == 1
    source = source_rows[0]
    assert (source["slot_id"], source["arrival_stock"], source["counted_arrival_stock"],
            source["capacity"], source["quality_flags"]) == ("T4-C2", 19, 19, 15, None)
    response = client.get("/api/v1/products/340")
    assert response.status_code == 200
    assert response.json()["latest_stock_observation"] == {
        "visit_id": 931854, "visited_at": "2008-04-04T05:37:00", "slot_count": 1,
        "capacity": 15, "arrival_stock": 19, "ending_stock": 0,
    }

def test_product_weekly_sales_are_ordered_and_unknown_products_return_404(client):
    response = client.get("/api/v1/products/6472/weekly-sales")
    assert response.status_code == 200
    rows = response.json()
    weeks = [row["week_start"] for row in rows]
    assert weeks and weeks == sorted(set(weeks))
    assert sum(row["units_sold"] for row in rows) == 8717
    for path in ("/api/v1/products/0", "/api/v1/products/0/weekly-sales"):
        assert client.get(path).status_code == 404
