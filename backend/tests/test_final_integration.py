from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.ie2 import Allocation
from app.services import analyst
from app.services.publish_ie2_diagnostics import check_diagnostics, read_diagnostics


def test_analyst_query_uses_bound_values_and_restricts_columns():
    plan = analyst.Query(intent="query", view="sales", columns=["name"], aggregate="sum",
                         measure="units_sold", filters=[dict(column="name", operator="contains", value="M&M")])
    sql, params = analyst.compile_query(plan)
    assert "retail_reporting.sales" in str(sql) and "M&M" not in str(sql)
    assert params == {"row_limit": 21, "p0": "M&M"}
    with pytest.raises(ValueError):
        analyst.compile_query(plan.model_copy(update={"columns": ["unavailable"]}))


def ask(monkeypatch, *replies, rows=None):
    """Post one question while the provider returns prepared replies in order."""
    queue = list(replies)

    class Provider:
        def json(self, *args):
            return queue.pop(0)

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(analyst, "provider", Provider)
    monkeypatch.setattr(analyst, "run_query", lambda *_: (["value"], [[4429]] if rows is None else rows))
    response = TestClient(app).post("/api/v1/analyst/query", json={"question": "Count sales rows"})
    assert response.status_code == 200
    assert not queue
    return response.json()


PLAN = '{"intent":"query","view":"sales","aggregate":"count"}'


def test_analyst_returns_rows_with_a_grounded_explanation(monkeypatch):
    body = ask(monkeypatch, PLAN, '{"answer":"There are 4429 weekly records."}')
    assert body["rows"] == [[4429]]
    assert body["explanation"] == "There are 4429 weekly records."


@pytest.mark.parametrize("reply", ['{"answer":"There are 5000 records."}', "not json", None])
def test_analyst_keeps_rows_when_the_explanation_is_not_verified(monkeypatch, reply):
    body = ask(monkeypatch, PLAN, reply)
    assert body["status"] == "ok" and body["rows"] == [[4429]]
    assert body["explanation"] is None


def test_analyst_skips_the_explanation_without_rows(monkeypatch):
    assert ask(monkeypatch, PLAN, rows=[])["explanation"] is None


def test_analyst_corrects_one_invalid_plan(monkeypatch):
    invalid = '{"intent":"query","view":"sales","columns":["secret"]}'
    assert ask(monkeypatch, invalid, PLAN, '{"answer":"4429"}')["status"] == "ok"
    assert ask(monkeypatch, invalid, invalid)["status"] == "unsupported"
    assert ask(monkeypatch, '{"intent":"unsupported"}')["status"] == "unsupported"


@pytest.mark.parametrize(("text", "expected"), [
    ("Doluluk oranı %98,6, net katkı 1142,28.", True),
    ("Net contribution is 1,142.28 with 13 visits.", True),
    ("Max Snickers Clusters 1.06oz sold 5 units from 24.11.2008.", False),
    ("The fill rate is 99.6%.", False),
    ("Net contribution rose by 252.", False),
    ("The fill rate is 0.99%.", False),
])
def test_explanation_numbers_must_come_from_the_rows(text, expected):
    rows = [["IE-2 policy", 13, 0.986, 1142.279]]
    assert analyst.grounded(text, "Compare the policies", rows) is expected


def test_aggregate_never_groups_by_its_own_measure():
    plan = analyst.Query(intent="query", view="sales", columns=["name", "units_sold"], aggregate="sum",
                         measure="units_sold", order_by="units_sold", descending=True, limit=1)
    sql = str(analyst.compile_query(plan)[0])
    assert sql.startswith("SELECT name, sum(units_sold) AS value FROM")
    assert "GROUP BY name ORDER BY value DESC" in sql
    with pytest.raises(ValueError, match="Group an aggregate"):
        analyst.compile_query(analyst.Query(intent="query", view="plans", columns=["dp_slots"],
                                            aggregate="max", measure="target_stock"))


def test_listed_rows_say_what_they_refer_to():
    plan = analyst.Query(intent="query", view="policies", columns=["net_contribution"])
    assert str(analyst.compile_query(plan)[0]).startswith("SELECT policy, visits_per_week, net_contribution FROM")


def test_policy_comparisons_keep_the_operator_baseline(monkeypatch):
    reply = ('{"intent":"query","view":"policies","columns":["net_contribution"],"limit":1,'
             '"filters":[{"column":"visits_per_week","operator":"eq","value":2}]}')

    class Provider:
        def json(self, *args):
            return reply
    monkeypatch.setattr(analyst, "provider", Provider)
    _, sql, params = analyst.plan_query("Compare the policies")
    assert "WHERE" not in str(sql) and params == {"row_limit": 21}


def test_diagnostics_filter_flags_and_classes():
    plan = analyst.Query(intent="query", view="diagnostics", columns=["name"], filters=[
        dict(column="dead_stock", operator="eq", value=1), dict(column="abc_class", operator="eq", value="C")])
    sql, params = analyst.compile_query(plan)
    assert "retail_reporting.diagnostics" in str(sql)
    assert params["p0"] == 1 and params["p1"] == "C"


def test_diagnostics_must_match_the_plan_and_recorded_sales():
    path = Path(__file__).resolve().parents[2] / "modules/ie2/report4/step4_products.csv"
    rows = read_diagnostics(path)
    assert sum(row["dead_stock"] for row in rows) == 6 and sum(row["slow_moving"] for row in rows) == 10
    assert next(row for row in rows if row["units_sold"] == 0)["weeks_of_cover"] is None
    plan = {"schedules": [{"products": [{"product_id": r["product_id"], "abc": r["abc_class"]} for r in rows]}]}
    sales = {row["product_id"]: (row["units_sold"], row["gross_profit"]) for row in rows}
    check_diagnostics(rows, plan, sales)
    with pytest.raises(ValueError, match="canonical"):
        check_diagnostics(rows, plan, {**sales, 155: (51, 42.79)})
    with pytest.raises(ValueError, match="different products"):
        check_diagnostics(rows[1:], plan, sales)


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
