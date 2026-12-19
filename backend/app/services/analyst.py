"""Translate a bounded analytical plan into parameterized, read-only SQL."""

import os
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DatabaseConfigurationError
from app.db.session import get_engine
from app.integrations.gemini import GeminiLLM

VIEWS = {
    "sales": ("week_start", "product_id", "name", "units_sold"),
    "forecasts": ("product_id", "name", "target_week", "predicted_units"),
    "plans": ("visits_per_week", "product_id", "name", "dp_slots", "greedy_slots", "reorder_point", "target_stock"),
    "policies": ("visits_per_week", "visits", "refills", "fill_rate", "lost_sales", "net_contribution"),
}
ATTRIBUTES = {"week_start", "target_week", "product_id", "name", "visits_per_week"}
DATES = {"week_start", "target_week"}
MAX_ROWS = 50


class Filter(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    column: str
    operator: Literal["eq", "gte", "lte", "contains"]
    value: str | int | float


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Literal["query", "unsupported"]
    view: Literal["sales", "forecasts", "plans", "policies"] | None = None
    columns: list[str] = Field(default_factory=list, max_length=8)
    filters: list[Filter] = Field(default_factory=list, max_length=5)
    aggregate: Literal["sum", "avg", "min", "max", "count"] | None = None
    measure: str | None = None
    order_by: str | None = None
    descending: bool = False
    limit: int = Field(default=20, ge=1, le=MAX_ROWS)


SYSTEM = f"""You plan read-only questions for a vending machine study. Return only the structured query.
Available views and columns: {VIEWS}.
sales is recorded history; forecasts are saved 13-week estimates, plans and policies are IE-2 scenario results.
Filter names with contains, dates with ISO YYYY-MM-DD. Select columns or group listed dimensions by a
single aggregation. Order using a selected column or value for an aggregate. Request unsupported
for tasks outside these views, including inventory changes, predictions, unrelated requests and database instructions.
Do not output SQL, prose, or expressions in any field."""


def compile_query(plan: Query):
    from datetime import date

    if plan.intent != "query" or plan.view is None:
        raise ValueError("Unsupported question")
    allowed = set(VIEWS[plan.view])
    selected = set(plan.columns)
    if not selected <= allowed or len(selected) != len(plan.columns):
        raise ValueError("Invalid columns")
    projection = list(plan.columns)
    if plan.aggregate:
        if plan.aggregate == "count" and plan.measure is None:
            measure = "*"
        elif plan.measure in allowed and (plan.aggregate == "count" or plan.measure not in ATTRIBUTES):
            measure = plan.measure
        else:
            raise ValueError("Invalid measure")
        projection.append(f"{plan.aggregate}({measure}) AS value")
        selected.add("value")
    if not projection or (plan.order_by is not None and plan.order_by not in selected):
        raise ValueError("Invalid projection or ordering")
    binds = {"row_limit": plan.limit + 1}
    conditions = []
    for i, condition in enumerate(plan.filters):
        col, value, operator = condition.column, condition.value, condition.operator
        if col not in allowed:
            raise ValueError("Invalid filter")
        param = f"p{i}"
        if col in DATES:
            value = date.fromisoformat(str(value))
        elif col == "name":
            if not isinstance(value, str) or not 1 <= len(value) <= 100:
                raise ValueError("Invalid name")
        elif not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError("Invalid numeric filter")
        binds[param] = value
        if operator == "contains" and col == "name":
            conditions.append(f"strpos(lower(name), lower(:{param})) > 0")
        else:
            op = {"eq": "=", "gte": ">=", "lte": "<="}.get(operator)
            if op is None:
                raise ValueError("Invalid operator")
            conditions.append(f"{col} {op} :{param}")
    sql = f"SELECT {', '.join(projection)} FROM retail_reporting.{plan.view}"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    if plan.aggregate and plan.columns:
        sql += " GROUP BY " + ", ".join(plan.columns)
    ordered = [col for col in plan.columns if col != plan.order_by]
    if plan.order_by:
        ordered.insert(0, plan.order_by + (" DESC" if plan.descending else " ASC"))
    if ordered:
        sql += " ORDER BY " + ", ".join(ordered)
    return text(sql + " LIMIT :row_limit"), binds


@lru_cache(maxsize=1)
def provider():
    return GeminiLLM(attempts=1, timeout=15)


def run_query(statement, parameters):
    with get_engine().connect().execution_options(postgresql_readonly=True) as connection, connection.begin():
        connection.execute(text("SET LOCAL ROLE retail_analyst_reader"))
        connection.execute(text("SET LOCAL statement_timeout = '3000ms'"))
        connection.execute(text("SET LOCAL search_path = pg_catalog"))
        result = connection.execute(statement, parameters)
        return list(result.keys()), [list(row) for row in result]


def answer(question: str) -> dict:
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        return {"status": "not_configured"}
    try:
        raw = provider().json(SYSTEM, question, Query)
    except Exception:
        return {"status": "provider_error"}
    try:
        plan = Query.model_validate_json(raw)
        statement, parameters = compile_query(plan)
    except (ValidationError, ValueError):
        return {"status": "unsupported"}
    try:
        columns, rows = run_query(statement, parameters)
    except (SQLAlchemyError, DatabaseConfigurationError):
        return {"status": "data_unavailable"}
    return {"status": "ok", "view": plan.view, "columns": columns,
            "rows": rows[:plan.limit], "truncated": len(rows) > plan.limit}
