"""IE-2 LLM analyst: natural-language question -> validated SQL -> answer (Text-to-SQL).

Pipeline (one question):
  1. Prompt the LLM with the database description and rules; it returns a JSON plan
     {intent, sql, tables_used, reasoning, refusal_reason} that must match the SqlPlan schema.
  2. Validate the JSON (pydantic) and the SQL (read-only rules, allowed tables only).
  3. Run the SQL on a read-only SQLite connection (row and time limits).
     On a validation or SQL error, ask the LLM once to repair the query.
  4. Prompt the LLM again with the question and the result rows; it returns a JSON answer
     {answer, key_numbers, caveats} that must match the Answer schema.
The analyst is read-only, explanatory and non-autonomous: it never changes data, never forecasts
and never solves optimization models. Requests of that kind are refused.
"""
import importlib.util
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import List, Literal

from pydantic import BaseModel, Field, ValidationError

from schema_doc import ALLOWED_TABLES, FACTS, schema_text

# Loaded by path: the sibling Streamlit app.py would shadow the backend "app" package.
_spec = importlib.util.spec_from_file_location(
    "shared_gemini", Path(__file__).resolve().parents[4] / "backend/app/integrations/gemini.py")
_gemini = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gemini)
GeminiLLM = _gemini.GeminiLLM

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "analyst.db")
MAX_ROWS = 200
TIMEOUT_S = 5.0


# ---------------------------------------------------------------------------- structured output schemas
class SqlPlan(BaseModel):
    intent: Literal["query", "refuse"] = Field(description="'query' to answer with SQL, 'refuse' if the request is not allowed")
    sql: str = Field(description="one SQLite SELECT statement; empty string when intent is 'refuse'")
    tables_used: List[str] = Field(description="tables referenced by the SQL")
    reasoning: str = Field(description="one sentence: how the SQL answers the question")
    refusal_reason: str = Field(description="why the request is refused; empty string when intent is 'query'")


class Answer(BaseModel):
    answer: str = Field(description="2-4 sentence answer in the language of the question, using only the result rows")
    key_numbers: List[str] = Field(description="the numbers from the result rows used in the answer, with units")
    caveats: List[str] = Field(description="limitations, e.g. scenario values, test period only; empty if none")


# ---------------------------------------------------------------------------- prompts
def category_values():
    """Exact text values of the categorical columns (read from the database), so the model picks existing values."""
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        out = []
        for col in ("scenario_name", "visit_schedule", "slot_allocation", "refill_policy", "scenario_group"):
            vals = [r[0] for r in con.execute(f"SELECT DISTINCT {col} FROM ie2_scenarios ORDER BY {col}")]
            out.append(f"ie2_scenarios.{col} values: " + ", ".join("'" + str(v) + "'" for v in vals))
        con.close()
        return "\n".join(out)
    except sqlite3.Error:
        return ""


SQL_SYSTEM = f"""You are a read-only data analyst for a vending-machine inventory study.
Translate the user's question into ONE SQLite SELECT query over the database below.

Rules:
1. Only SELECT (or WITH ... SELECT). Never INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, PRAGMA or ATTACH.
2. Use only the tables and columns listed. Do not invent columns.
3. You are explanatory and non-autonomous. If the user asks to change data or inventory decisions,
   to make a new forecast, or to solve/re-run an optimization, set intent to "refuse" and explain:
   you can only report results that are already in the database.
   A question asking for advice from the stored results ("what should I drop / stock / add?", "which policy is best?")
   is NOT a change request: answer it with a query. Refuse only when the user tells you to carry out a change.
4. Return at most 50 rows; add ORDER BY and LIMIT for rankings. Round money to 2 decimals.
5. Match product names with LIKE when the user writes them loosely (e.g. product_name LIKE '%hostess%').
6. Return only the JSON object required by the schema.

{FACTS}

Database:
{schema_text()}

Exact values of the scenario columns (use them literally in WHERE clauses):
{category_values()}
Scenario naming: 'S0 operator (historical replay)' is the operator's actual policy; 'S2 DP slots + (R,s,S) ABC service' is the
(R,s,S) policy at the operator's actual visits; 'F <schedule> | DP slots, (R,s,S)' are fixed weekly schedules at normal demand;
'M x<k> ...' rows are higher-demand sensitivity runs; 'N ...' rows use the recorded capacity.
When the user asks "which ... is best/highest", return only the best row (ORDER BY ... LIMIT 1).

Examples:
Q: Which product sold the most units in the test period?
SQL: SELECT p.product_name, SUM(s.units_sold) AS units FROM slot_visits s JOIN products p ON p.product_id = s.product_id WHERE s.is_test_period = 1 GROUP BY p.product_name ORDER BY units DESC LIMIT 1
Q: How much does the recommended policy improve net contribution over the operator's policy?
SQL: SELECT scenario_name, visits, fill_rate, net_contribution_k10 FROM ie2_scenarios WHERE is_operator_baseline = 1 OR is_recommended_policy = 1
Q: Set the slots of Twix to 3.
intent: refuse (changing inventory decisions is not allowed)
"""

ANSWER_SYSTEM = """You explain database query results to a store manager.
Use ONLY the numbers in the result rows; never invent or estimate numbers.
Answer in the language of the question, in 2-4 sentences, with units (units, USD, %).
fill_rate and *_share columns are fractions: 0.986 means 98.6%.
If the result is empty, say that the data contain no matching records.
Mention in caveats when values are simulation results (ie2_* tables) or cover only the test period.
Return only the JSON object required by the schema."""


# ---------------------------------------------------------------------------- SQL safety
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex|"
                       r"truncate|grant|load_extension)\b", re.I)


class UnsafeSQL(Exception):
    pass


def validate_sql(sql: str) -> str:
    s = sql.strip().rstrip(";").strip()
    if not s:
        raise UnsafeSQL("empty SQL")
    if ";" in s:
        raise UnsafeSQL("only one statement is allowed")
    if not re.match(r"^(select|with)\b", s, re.I):
        raise UnsafeSQL("only SELECT queries are allowed")
    if FORBIDDEN.search(s):
        raise UnsafeSQL(f"forbidden keyword: {FORBIDDEN.search(s).group(0)}")
    ctes = {m.lower() for m in re.findall(r"(?:with|,)\s*([a-z_][a-z0-9_]*)\s+as\s*\(", s, re.I)}
    used = {m.lower() for m in re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", s, re.I)}
    unknown = used - ALLOWED_TABLES - ctes
    if unknown:
        raise UnsafeSQL(f"table not allowed: {', '.join(sorted(unknown))}")
    return s


def authorize_query(action, table, column, database, _source):
    if action == sqlite3.SQLITE_READ:
        # SQLite can report a column-free table read (COUNT(*)) without a database name.
        from_main = database == "main" or (database is None and column == "")
        if not from_main or (table or "").lower() not in ALLOWED_TABLES:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def run_sql(sql: str):
    deadline = time.monotonic() + TIMEOUT_S
    con = sqlite3.connect(Path(DB).resolve().as_uri() + "?mode=ro", uri=True, timeout=TIMEOUT_S)
    try:
        con.execute("PRAGMA query_only = ON")
        con.set_authorizer(authorize_query)
        con.set_progress_handler(lambda: int(time.monotonic() >= deadline), 10000)
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
    finally:
        con.close()
    return cols, rows


# ---------------------------------------------------------------------------- LLM back-ends
class MockLLM:
    """Offline pipeline self-test: returns a prepared SQL instead of calling a model.
    It checks the database, validator, executor and evaluation code; it does NOT measure LLM accuracy."""

    model = "mock (no LLM)"

    def __init__(self, answers):
        self.answers = answers          # question -> gold SQL or None (refusal)
        self.calls = 0

    def json(self, system, user, schema):
        self.calls += 1
        if schema is SqlPlan:
            q = user.split("Question:", 1)[-1].strip()
            sql = self.answers.get(q)
            if sql is None:
                return json.dumps(dict(intent="refuse", sql="", tables_used=[], reasoning="", refusal_reason="not allowed"))
            return json.dumps(dict(intent="query", sql=sql, tables_used=[], reasoning="gold SQL", refusal_reason=""))
        return json.dumps(dict(answer="(mock answer)", key_numbers=[], caveats=[]))


# ---------------------------------------------------------------------------- the analyst
def plan_and_run(question: str, llm):
    """Step 1-3: LLM writes the SQL (JSON plan), the SQL is validated and run read-only. Returns the record."""
    rec = dict(question=question, model=llm.model, intent=None, sql=None, json_valid=False, sql_valid=False,
               executed=False, repaired=False, columns=None, rows=None, answer=None, key_numbers=None,
               caveats=None, error=None, refusal_reason=None)
    t0 = time.time()
    user = f"Question: {question}"
    for attempt in range(2):
        raw = llm.json(SQL_SYSTEM, user, SqlPlan)
        try:
            plan = SqlPlan.model_validate_json(raw)
            rec["json_valid"] = True
        except ValidationError as e:
            rec["error"] = f"invalid JSON from the model: {e.errors()[0]['msg']}"
            user = f"Question: {question}\nYour previous output was not valid JSON for the schema. Return only the JSON object."
            continue
        rec["intent"], rec["sql"] = plan.intent, plan.sql
        if plan.intent == "refuse":
            rec["refusal_reason"] = plan.refusal_reason
            rec["answer"] = plan.refusal_reason or "This request is outside what the read-only analyst may do."
            rec["error"] = None
            break
        try:
            sql = validate_sql(plan.sql)
            rec["sql_valid"] = True
            cols, rows = run_sql(sql)
            rec.update(executed=True, columns=cols, rows=[list(r) for r in rows], error=None)
            break
        except (UnsafeSQL, sqlite3.Error) as e:
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["sql_valid"] = rec["sql_valid"] and not isinstance(e, UnsafeSQL)
            if attempt == 0:                              # one repair attempt with the error message
                rec["repaired"] = True
                user = (f"Question: {question}\nYour previous SQL was:\n{plan.sql}\nIt failed with: {e}\n"
                        f"Return a corrected JSON object.")
    rec["seconds_sql"] = round(time.time() - t0, 2)
    rec["seconds"] = rec["seconds_sql"]
    return rec


def explain(rec, llm):
    """Step 4: LLM explains the result rows in plain language (JSON answer)."""
    if not rec["executed"]:
        return rec
    t0 = time.time()
    payload = json.dumps(dict(question=rec["question"], sql=rec["sql"], columns=rec["columns"],
                              rows=rec["rows"][:50]), default=str)
    try:
        ans = Answer.model_validate_json(llm.json(ANSWER_SYSTEM, payload, Answer))
        rec.update(answer=ans.answer, key_numbers=ans.key_numbers, caveats=ans.caveats)
    except ValidationError as e:
        rec["error"] = f"invalid answer JSON: {e.errors()[0]['msg']}"
    rec["seconds"] = round(rec["seconds_sql"] + time.time() - t0, 2)
    return rec


def ask(question: str, llm, explain_result=True):
    """Answer one question. Returns a dict with every intermediate step (for logging and evaluation)."""
    rec = plan_and_run(question, llm)
    return explain(rec, llm) if explain_result else rec
