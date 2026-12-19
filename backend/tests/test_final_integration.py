import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.ie2 import Allocation
from app.services import analyst


def test_analyst_query_uses_bound_values_and_restricts_columns():
    plan = analyst.Query(intent="query", view="sales", columns=["name"], aggregate="sum",
                         measure="units_sold", filters=[dict(column="name", operator="contains", value="M&M")])
    sql, params = analyst.compile_query(plan)
    assert "retail_reporting.sales" in str(sql) and "M&M" not in str(sql)
    assert params == {"row_limit": 21, "p0": "M&M"}
    with pytest.raises(ValueError):
        analyst.compile_query(plan.model_copy(update={"columns": ["unavailable"]}))


def test_analyst_returns_only_query_rows(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    class Provider:
        def json(self, *args):
            return '{"intent":"query","view":"sales","aggregate":"count"}'
    monkeypatch.setattr(analyst, "provider", Provider)
    monkeypatch.setattr(analyst, "run_query", lambda *_: (["value"], [[4429]]))
    response = TestClient(app).post("/api/v1/analyst/query", json={"question": "Count sales rows"})
    assert response.status_code == 200
    assert response.json()["rows"] == [[4429]]


def test_ie2_rejects_threshold_above_target():
    with pytest.raises(ValueError, match="Invalid IE-2 threshold"):
        Allocation(product_id=1, name="Product", abc="A", observed_slots=1, dp_slots=1, greedy_slots=1,
                   capacity=9, reorder_point=11, target_stock=9)


def test_database_connections_return_exact_floats(monkeypatch):
    from sqlalchemy import event

    from app.db import session

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:password@localhost/test")
    session.get_engine.cache_clear()
    try:
        assert event.contains(session.get_engine(), "connect", session.use_exact_floats)
    finally:
        session.get_engine.cache_clear()
