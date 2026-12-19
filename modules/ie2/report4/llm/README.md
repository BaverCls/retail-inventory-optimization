# IE-2 LLM analyst (Text-to-SQL)

Read-only, explanatory and non-autonomous analyst for vending machine 9561. A manager asks a question in
plain language; the analyst writes one SQL query, checks it, runs it on a read-only copy of the data and
explains the result. It never changes data, never forecasts and never solves optimization models.

## Pipeline

```
question
  -> LLM (Gemini) + prompt with database description, rules, examples
  -> JSON plan {intent, sql, tables_used, reasoning, refusal_reason}   (pydantic schema, structured output)
  -> SQL validator: one SELECT/WITH statement, no write keywords, allowed tables only
  -> read-only SQLite connection (query_only, 5 s time limit, 200 rows)   [one repair attempt on error]
  -> LLM + result rows
  -> JSON answer {answer, key_numbers, caveats}                         (pydantic schema)
```

## Files

| File | Purpose |
|---|---|
| `build_db.py` | Builds `analyst.db` (SQLite) from the curated repo workbook and `../IE2_Report4_Results_v2.xlsx`. An explicit local `../data.xlsx` takes precedence. |
| `schema_doc.py` | Table and column descriptions given to the LLM; list of allowed tables |
| `analyst.py` | Prompts, JSON schemas, SQL validator, read-only execution, Gemini and mock back-ends |
| `ask.py` | Ask questions from the terminal |
| `app.py` | Web interface (Streamlit): generated SQL, result table and answer; database browser; evaluation results |
| `questions.json` | 22 reference questions with gold SQL (19 query, 3 refusal) |
| `evaluate.py` | Execution accuracy, JSON/SQL validity, refusal accuracy -> `eval_results.csv`, `eval_summary.json` |
| `test_safety.py` | Validator and read-only connection tests (no LLM needed) |

## Database tables

Observed: `products`, `visits`, `slot_visits`, `weekly_product_sales`.
IE-2 results: `ie2_product_parameters`, `ie2_scenarios`, `ie2_product_results`, `ie2_pareto_dead_stock`.

## Run

```
pip install -r requirements.txt
python build_db.py            # after the IE-2 chain (step2 ... build_results_xlsx.py)
python -m pytest test_safety.py
python evaluate.py --mock     # offline pipeline self-test (gold SQL, no LLM)
$env:GEMINI_API_KEY = "..."   # PowerShell; key from Google AI Studio
python ask.py "Which product cost us the most in lost sales?"
streamlit run app.py         # web interface in the browser
python evaluate.py            # real evaluation with Gemini
```

`GEMINI_MODEL` can be set to a specific model name; otherwise the newest available stable "flash" model is
chosen. `GEMINI_THINKING` (default low; minimal, low, medium, high or none) sets the reasoning depth. `python evaluate.py` scores the SQL step only; add `--explain` to also generate the answers. Rate-limit and network errors are retried automatically; after an interruption run `python evaluate.py --resume` to continue.
Never commit the API key.

The prototype checks access to local SQLite tables during query execution and runs
with a read-only connection, row limit and execution timeout. The common FastAPI
and React Analyst still requires the reporting sources and privileges described in
the pending [CENG-2 contract](../../../../docs/contracts/ceng2-contract.md).
