import json

import pytest
from fastapi.testclient import TestClient

from app.integrations import scenario as results
from app.main import app

SCENARIO = {
    "scenario_id": "A_visits_5", "group": "A. Visit schedule", "description": "Current slot plan, 5/wk Mon-Fri",
    "visit_schedule": "5/wk Mon-Fri", "visits_per_week": 5, "slot_allocation": "current (Aug 2008)",
    "replenishment_policy": "fill to par", "demand_multiplier": 1.0, "walk_away_prob": 0.7, "horizon_days": 28,
    "replications": 10, "seed": 2026, "slots_used": 32, "products_on_shelf": 25, "shelf_units": 413,
}
RESULTS = {
    "title": "test", "status": "model-generated", "data_source": "workbook",
    "demand_model": {"distribution": "NB", "weekend_factor": 0.44, "weekend_sd": 0.41, "products": 25},
    "walk_away_prob": {"value": 0.7, "supported_range": [0.37, 0.79], "kind": "derived"},
    "horizon_days": 28, "replications": 10, "start": "Monday, machine full",
    "assumptions": ["visit cost 10 per visit (assumed)"], "how_to_read": "compare within one horizon",
    "kpi_definitions": {"fill_rate": {"unit": "share", "meaning": "units sold / demand"}},
    "scenarios": [SCENARIO],
    "kpis": [
        {"scenario_id": "A_visits_5", "kpi": "fill_rate", "mean": 0.97, "ci_low": 0.96, "ci_high": 0.98, "unit": "share"},
        {"scenario_id": "A_visits_5", "kpi": "lost_sales", "mean": 43.5, "ci_low": float("nan"), "ci_high": 45.0,
         "unit": "units"},
    ],
}
PRODUCTS = (
    "scenario_id,product_id,name,demand,first_choice_sales,substitute_sales,lost_sales,stockout_days,"
    "fill_rate_first_choice,share,slots,shelf_units\n"
    "A_visits_5,155,Strwbry Pop-Tarts,30.5,30.5,0.1,0.0,0.0,1.0,0.016,1,15\n"
    "A_visits_5,393,Skittles,22.0,0.0,0.0,15.4,11.9,,0.011,0,0\n"
    "B_ie2_alloc_5,155,Strwbry Pop-Tarts,30.5,30.5,0.1,0.0,0.0,1.0,0.016,1,15\n"
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    (tmp_path / results.RESULTS_FILE).write_text(json.dumps(RESULTS), encoding="utf-8")
    (tmp_path / results.PRODUCTS_FILE).write_text(PRODUCTS, encoding="utf-8")
    monkeypatch.setenv("SCENARIO_RESULTS_DIR", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_list_attaches_kpis_to_each_scenario(client):
    body = client.get("/api/v1/scenarios").json()
    assert body["walk_away_prob"]["supported_range"] == [0.37, 0.79]
    assert "kpis" not in body
    kpis = body["scenarios"][0]["kpis"]
    assert kpis["fill_rate"] == {"mean": 0.97, "ci_low": 0.96, "ci_high": 0.98, "unit": "share"}
    assert kpis["lost_sales"]["ci_low"] is None  # non-finite values become null


def test_detail_returns_only_that_scenarios_products(client):
    body = client.get("/api/v1/scenarios/A_visits_5").json()
    assert body["scenario_id"] == "A_visits_5"
    assert [p["product_id"] for p in body["products"]] == [155, 393]
    delisted = body["products"][1]
    assert delisted["slots"] == 0 and delisted["fill_rate_first_choice"] is None


def test_unknown_scenario_is_404(client):
    assert client.get("/api/v1/scenarios/nope").status_code == 404


def test_missing_results_are_503(tmp_path, monkeypatch):
    monkeypatch.setenv("SCENARIO_RESULTS_DIR", str(tmp_path / "missing"))
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/scenarios")
    assert response.status_code == 503
    assert response.json() == {"detail": "Scenario results are unavailable"}


def test_invalid_saved_results_are_503(client, tmp_path):
    invalid = {**RESULTS, "walk_away_prob": {"value": 0.7}}
    (tmp_path / results.RESULTS_FILE).write_text(json.dumps(invalid), encoding="utf-8")
    assert client.get("/api/v1/scenarios").status_code == 503
    assert client.get("/api/v1/scenarios/A_visits_5").status_code == 503


@pytest.mark.parametrize("content", ["scenario_id,product_id\n", "scenario_id,product_id\nA_visits_5,155\n"])
def test_missing_or_invalid_product_rows_are_503(client, tmp_path, content):
    (tmp_path / results.PRODUCTS_FILE).write_text(content, encoding="utf-8")
    assert client.get("/api/v1/scenarios/A_visits_5").status_code == 503


def test_saved_report5_results_match_the_schema(monkeypatch):
    if not (results.DEFAULT_RESULTS_DIR / results.RESULTS_FILE).exists():
        pytest.skip("Report No. 5 results are not present")
    monkeypatch.delenv("SCENARIO_RESULTS_DIR", raising=False)
    with TestClient(app) as test_client:
        listing = test_client.get("/api/v1/scenarios")
        detail = test_client.get("/api/v1/scenarios/A_visits_5")
    assert listing.status_code == 200 and len(listing.json()["scenarios"]) == 55
    assert detail.status_code == 200 and len(detail.json()["products"]) == 25
