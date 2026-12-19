# CENG-1 backend

Python 3.11+, FastAPI, SQLAlchemy, Alembic, and PostgreSQL via psycopg.
Run these PowerShell commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
```

If Windows resolves `python` to an unusable app alias, use `py -3` or the path
to the installed Python executable. On POSIX systems use `python3` and
`.venv/bin/python`.

## Load PostgreSQL and start FastAPI

1. Create a dedicated, empty PostgreSQL database such as `retail_9561`.
2. Set `DATABASE_URL` in the environment or copy [`.env.example`](../.env.example)
   to an ignored root `.env` and supply local credentials. Use the
   `postgresql+psycopg://` scheme. The environment takes precedence.
3. Apply the migration, load the workbook, and start the backend:

   ```powershell
   .\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
   .\.venv\Scripts\python.exe -m app.services.ingestion --source data/reference/Otomat_9561_Veri_Seti.xlsx
   $env:UVICORN_PORT = "8001"
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1
   ```

Each successful import replaces the four canonical tables for the dedicated
9561 dataset in one transaction. The command prints prepared and loaded counts
and preserves the workbook and saved analytical results. A reload must retain
product IDs referenced by saved runs. The loader rejects a database with visits for
another machine. A validation or load failure leaves the last
successful snapshot available. Use `--validate-only` to inspect the input
without a database.

`GET /health` reports liveness without opening a database connection.
With the example port, visit [FastAPI documentation](http://127.0.0.1:8001/docs)
to call the [core data endpoints](../docs/api/api-design.md). Set
`UVICORN_PORT` in the shell before starting Uvicorn. Its default is 8000.
Set the Vite proxy target to the same port. [Frontend configuration](../frontend/README.md#run-on-windows)

## Generate weekly forecasts

After migrating and loading the canonical dataset, run:

```powershell
.\.venv\Scripts\python.exe -m app.services.forecasting
.\.venv\Scripts\python.exe -m app.services.forecasting --product-id 6472 --horizon 8
```

Each invocation saves a forecast run. The default future horizon is four weeks.
See [weekly forecasting](../docs/forecasting.md) for the split, settings, and metrics
or [API design](../docs/api/api-design.md#forecasting-api) to read saved results.

## Compare saved assortment inputs

Run both solvers against the same manifest. The forecast-backed demo uses an
existing saved forecast UUID and a provisional capacity budget.

```powershell
$forecastRunId = "<saved forecast run UUID>"
.\.venv\Scripts\python.exe -m app.services.optimization --input data/reference/assortment-forecast-demo.json --forecast-run $forecastRunId
```

The [optimization guide](../docs/optimization.md) defines both input modes and
explains how to reproduce the demonstration. The
[read API](../docs/api/api-design.md#optimization-api) serves completed results.

## Validation

For the final IE-2 application screens, run `prepare_handoff.py`, `step2.py`
and `step3.py` as in the [reproduction guide](../docs/planning/final-integration-qa.md),
then run `export_platform.py` from that replay's output directory. From the repo
root, publish with `.\.venv\Scripts\python.exe -m app.services.publish_ie2 <platform_plan.json>`.
If the matching forecast already exists in a different database, provide
`FORECAST_SOURCE_DATABASE_URL` to copy that verified snapshot without retraining.
Then attach IE-2's ABC and dead-stock results with
`.\.venv\Scripts\python.exe -m app.services.publish_ie2_diagnostics modules/ie2/report4/step4_products.csv`.
The Analyst reads the restricted reporting views created by the migrations.
Supply `GEMINI_API_KEY` in the server environment or the ignored root `.env`.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m app.services.profile_dataset --output docs/data/dataset-profile.md
```

The automated suite reads the actual workbook and uses a temporary SQLite
database with foreign keys enabled. It requires no personal PostgreSQL
credentials. To verify the real dialect, migrate a dedicated empty PostgreSQL
database, run the import twice, run `alembic -c backend/alembic.ini check` from
the project virtual environment, then compare the reported counts and query
`/api/v1/overview` and a product detail. The migration, loader, and FastAPI
session code use PostgreSQL for the deployed data path.

Workbook parsing, canonical preprocessing, ingestion, and read queries are
under `app/services/`. `app/models/` owns persistence, `app/schemas/` defines
response shapes, and `app/api/` handles HTTP routing.
`app/integrations/assortment.py` adapts recorded assignments and saved forecasts
for the provisional comparison. Downstream integrations follow the
[owner contracts](../docs/contracts/).
