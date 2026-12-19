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
import json
import os
import re
import sqlite3
import time
from typing import List, Literal

from pydantic import BaseModel, Field, ValidationError

from schema_doc import ALLOWED_TABLES, FACTS, schema_text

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


def run_sql(sql: str):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)       # read-only connection
    con.execute("PRAGMA query_only = ON")
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > TIMEOUT_S else 0, 10000)
    try:
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
    finally:
        con.close()
    return cols, rows


# ---------------------------------------------------------------------------- LLM back-ends
class GeminiLLM:
    """Gemini through the google-genai SDK. Needs GEMINI_API_KEY (or GOOGLE_API_KEY)."""

    def __init__(self, model=None):
        from google import genai
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("Set GEMINI_API_KEY first (Google AI Studio -> Get API key).")
        from google.genai import types
        timeout_s = float(os.environ.get("GEMINI_TIMEOUT_S", "60"))      # a hung request is cut and retried
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
        self.model = model or os.environ.get("GEMINI_MODEL") or self.pick_model()
        self.thinking = os.environ.get("GEMINI_THINKING", "low").strip().lower() or None   # minimal/low/medium/high
        if self.thinking in ("none", "off", "default"):
            self.thinking = None
        self.calls = 0

    def pick_model(self):
        names = []
        for m in self.client.models.list():
            n = m.name.split("/")[-1]
            actions = getattr(m, "supported_actions", None) or []
            if "generateContent" in actions and "flash" in n and not re.search(r"image|tts|audio|live|embed", n):
                names.append(n)
        if not names:
            raise RuntimeError("No Gemini flash model found; set GEMINI_MODEL to a model name from Google AI Studio.")
        stable = [n for n in names if "preview" not in n and "exp" not in n] or names
        return sorted(stable, key=lambda n: [int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", n)])[-1]

    def config(self, system, schema):
        from google.genai import types
        kw = dict(system_instruction=system, temperature=0.0, response_mime_type="application/json",
                  response_schema=schema)
        if self.thinking:                                # short reasoning is enough for one SQL query: faster
            kw["thinking_config"] = types.ThinkingConfig(thinking_level=self.thinking.upper())
        return types.GenerateContentConfig(**kw)

    def json(self, system, user, schema):
        for attempt in range(5):
            try:
                self.calls += 1
                r = self.client.models.generate_content(model=self.model, contents=user,
                                                        config=self.config(system, schema))
                return r.text
            except Exception as e:
                if self.thinking and re.search(r"thinking", str(e), re.I):   # model without thinking levels
                    self.thinking = None
                    continue
                msg = f"{type(e).__name__} {e}"
                if re.search(r"per ?day|PerDay", msg):              # daily quota: retrying today is useless
                    raise RuntimeError("Daily free-tier quota of this model is used up. Run again tomorrow with "
                                       "--resume, or set GEMINI_MODEL to another model.") from e
                transient = (r"429|RESOURCE_EXHAUSTED|500|502|503|504|UNAVAILABLE|INTERNAL|getaddrinfo|connect|"
                             r"timeout|timed out|disconnect|RemoteProtocol|ReadError|WriteError|reset")
                if attempt == 4 or not re.search(transient, msg, re.I):
                    raise
                wait = 10 * (attempt + 1)
                print(f"   (temporary error: {type(e).__name__}; retrying in {wait} s)")
                time.sleep(wait)                         # rate limit or network error: wait and retry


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
