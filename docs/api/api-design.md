# Core retail data API

The CENG-1 FastAPI service exposes read-only historical data and saved analytical
results for vending machine 9561. Data endpoints require a migrated and loaded
PostgreSQL database. FastAPI serves OpenAPI at `/docs` on the configured backend
port. [Backend setup](../../backend/README.md)

| Route | Response |
| --- | --- |
| `GET /health` | `{"status":"ok"}` for process liveness, independently of database configuration |
| `GET /api/v1/overview` | Machine ID, earliest and latest visit timestamps, visit count, historical catalog count, distinct products at the latest visit, sales totals, and empty-on-arrival rate |
| `GET /api/v1/overview/weekly-sales` | Machine totals by Monday, oldest first |
| `GET /api/v1/overview/machine` | Slots at the final recorded visit with product, capacity, arrival and ending stock, plus the visit whose product set changed most from the one before it |
| `GET /api/v1/overview/products` | Whole catalog with sales totals and `weekly_units` aligned to one list of `weeks`; null marks a week without an observation |
| `GET /api/v1/products` | Paginated catalog metadata with `items`, `page`, `page_size`, and `total` for the filtered catalog |
| `GET /api/v1/products/{product_id}` | Product metadata, full-period sales totals, and latest documented stock observation if available |
| `GET /api/v1/products/{product_id}/weekly-sales` | Product-week sales totals, distinct slot count, mean capacity, and mean unit price, oldest first |

Catalog metadata contains `product_id`, `name`, `category`, and `manufacturer`.
List items also include `present_at_latest_machine_visit`, which reports
whether a product was assigned at the final recorded visit.
List search matches a case-insensitive name substring or exact numeric ID.
Category is an optional case-insensitive exact match. Pagination is one-based
with a default page size of 8 and a maximum of 100, ordered by name then ID.

Sales totals include `units_sold`, `revenue`, `gross_profit`, `units_spoiled`,
`slot_observations`, and `empty_on_arrival_count`. The API uses curated slot
records and serializes decimal quantities as JSON strings to preserve precision.
Currency is unspecified. The empty-on-arrival rate is the number of empty
observations divided by total slot observations, on a 0–1 scale. An empty
database yields a null rate and no dates.

Product detail sums arrival stock, ending stock, and capacity across the
product's slots at its last observed visit. The response includes its timestamp,
visit ID and slot count. A `present_at_latest_machine_visit` field distinguishes
historical stock from the final recorded assortment. Dates and times describe
the workbook's historical observations. Weekly responses retain observed zero
sales and omit weeks with no observations for that series.

Unknown products return HTTP 404. Invalid query or path parameters return 422.
Missing database configuration and connection failures return 503. A schema
error requires checking the applied migration.

## Forecasting API

These routes read completed runs created by the [forecasting CLI](../forecasting.md).

| Route | Response |
| --- | --- |
| `GET /api/v1/forecasts` | Latest saved summary per product, including ineligible products |
| `GET /api/v1/forecasts/{product_id}` | Run settings, input coverage, train/test dates, preference, and both model outcomes |
| `GET /api/v1/forecasts/{product_id}/evaluation` | Dated holdout predictions with actuals and model metrics |
| `GET /api/v1/forecasts/{product_id}/future` | Dated predictions beyond the run's anchor week with null actuals |

Product routes default to the latest run for that product and accept an optional
`run_id` UUID. An unknown product or unavailable run returns 404. An invalid
ID format returns 422. A saved result with insufficient history, an inactive
product, or a model failure returns the available status and series, which may
be empty. These are prototype CENG-1 read endpoints. Shared analytical interfaces
remain subject to owner and consumer review.

## Historical Report 4 forecast API

The read-only routes use the prefix `/api/v1/forecasting/report-4/runs`.
Report 4 run UUIDs belong to a separate protocol from `/api/v1/forecasts`.

| GET suffix | Response |
| --- | --- |
| Empty suffix | Saved historical runs, newest first. Optional `limit` (1–100, default 50) and `offset` (default 0). An empty result is `[]`. |
| `/{run_id}` | Protocol, scope, windows, canonical input digest, settings, operator baseline, coverage and product eligibility. |
| `/{run_id}/evaluation?horizon=4&product_id=155` | Saved available-per-method `metrics` and recomputed `common_metrics` for horizon 1 or 4. With a product ID, both bases include product metrics when available, plus explicit origins and targets, observed and predicted units, stockout flags and model outcomes. |
| `/{run_id}/handoff` | Fixed-origin planning inputs for all pre-test candidates, the exclusive `planning_cutoff`, and `assortment_input_ready` flags alongside unavailable fits and their reasons. |
| `/{run_id}/products/{product_id}/planning` | Handoff row and the separate historical planning series. Successful products have 13 predictions. |

Metric payloads carry null reasons and observed, paired, positive, zero,
failed, ineligible and fallback counts. MAPE, WAPE and Bias are fractions.
Common metrics intersect valid predictions from all four methods by
product and target week. Counts on that basis describe the intersection.
Failure and coverage counts for the scheduled cohort remain in `metrics`.
Fixed-origin planning and rolling-origin evaluation use separate reads. A saved
product outside the retrospective cohort can have an empty evaluation series
and a planning outcome. The established error payload covers unknown run or
product (404), invalid inputs (422), and database unavailability (503).
[Forecasting methodology](../forecasting.md)

## Optimization API

These routes read completed comparisons saved by the
[optimization CLI](../optimization.md).

| Route | Response |
| --- | --- |
| `GET /api/v1/optimization/runs` | Paginated `items`, `page`, `page_size`, `total`. Items contain run metadata and both algorithm summaries. |
| `GET /api/v1/optimization/runs/{run_id}` | Run metadata, both results with selected product IDs, the shared candidate snapshot, and excluded products with reasons |

List order is newest first by creation time and UUID. Pagination defaults to
page 1 and 20 runs per page, with a maximum page size of 100. Run metadata
contains `run_id`, `created_at`, `approval_status`,
`approval_reference`, `provenance`, `source_forecast_run` with anchor
and horizon if used, candidate/exclusion counts, budget and units, warnings,
`objective_difference`, and `relative_objective_gap`. The `results`
array exposes each algorithm's objective, status, capacity used, remaining
capacity, utilization, selected count, and `runtime_ns`. Contributions and
objectives are decimal strings. Ratios are numbers between zero and one and
are null when their denominator is zero. Check the declared units and
provenance before displaying or interpreting a provisional run.

An unknown UUID returns 404. Malformed UUIDs and invalid pagination return
422. Database availability failures follow the existing 503 handling.

## Scenario API (optional, CEN-2)

These routes read the saved what-if results written by the
[scenario engine](../../modules/scenario-engine/ROADMAP.md). They use no
database and run no simulation; the results are model-generated.

| Route | Response |
| --- | --- |
| `GET /api/v1/scenarios` | Result metadata (`title`, `status`, `data_source`, `demand_model`, `walk_away_prob` with its supported range, `horizon_days`, `replications`, `start`, `assumptions`, `how_to_read`), `kpi_definitions` with unit and meaning, and `scenarios`. Each scenario has its settings and `kpis` keyed by KPI name with `mean`, `ci_low`, `ci_high` (95% confidence interval over replications) and `unit`. |
| `GET /api/v1/scenarios/{scenario_id}` | One scenario as above plus `products`: per-product means of demand, first-choice and substitute sales, lost sales, stock-out days, slots and shelf units |

The files are read from `SCENARIO_RESULTS_DIR`, by default
`modules/scenario-engine/outputs/report5`. Non-finite numbers are returned as
null. An unknown scenario returns 404. Missing, unreadable or schema-invalid
results return 503 with `{"detail":"Scenario results are unavailable"}`.

## IE-2 plan API

| Route | Response |
| --- | --- |
| `GET /api/v1/ie2/plan` | The latest published `run_id` and `plan`, with the source forecast run, operator baseline and four visit schedules. Each schedule contains DP and Greedy slots, objectives, `reorder_point`, `target_stock` and simulated performance. |

The route runs no solver. It returns 404 when no plan is published.

## AI Analyst API

| Route | Response |
| --- | --- |
| `POST /api/v1/analyst/query` | Accepts `{"question": "..."}` with 1 to 500 characters. Returns `status`, `view`, `columns`, `rows`, `truncated` and `explanation`. |

A missing key, provider failure, unavailable data or unsupported question returns
200 with the corresponding `status`. `explanation` is null when there are no rows,
the provider fails, or a stated number cannot be matched to the result.
[Access controls](../contracts/ceng2-contract.md#text-to-sql)

## Error responses

OpenAPI documents the existing responses for database-backed reads. An
unknown product, unavailable forecast for a product, or missing optimization
run returns `404` with a string `detail`. Invalid path and query parameters
return FastAPI's `422` validation payload. Database configuration or
connectivity errors mapped by the application return `503` with
`{"detail":"Historical data is unavailable"}`. `GET /health` checks liveness
independently.

## Integration scope

The dashboard consumes these read routes through its workspace adapter.
Demand Forecast pins related requests to the listed run. Assortment displays
saved comparisons and provenance. Scenario Sandbox displays the saved what-if
results with their assumptions. Replenishment and the 32-slot assortment read the
published IE-2 plan. [Frontend integration](../../frontend/README.md)
