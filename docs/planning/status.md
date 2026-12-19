# Implementation status

## CENG-1 data platform

- The curated 9561 workbook has been [profiled](../data/dataset-profile.md).
  Canonical fields, provenance, and known source limitations are documented in
  the [data dictionary](../data/data-dictionary.md).
- Preprocessing validates source structure, primary keys, foreign keys, and
  timestamps. It regenerates weekly data and reconciles both workbook controls.
- SQLAlchemy models and an initial Alembic migration define the four-table
  [PostgreSQL schema](../database/schema.md). Ingestion loads the dataset
  atomically and verifies the resulting counts.
- The versioned [read API](../api/api-design.md) exposes overview, catalog,
  dated stock observations, and historical weekly sales. `/health` still
  reports process liveness independently of the database.

Migration, repeat ingestion, counts, and read API responses were verified on
Supabase and in an isolated local PostgreSQL 18 cluster. See the [backend setup](../../backend/README.md)
for reproduction and the separate automated suite.

## CENG-1 forecasting implementation

Holt-Winters and Gradient Boosting use canonical weekly sales and a chronological
holdout. The CLI persists fit configurations, evaluations, and separate future
series. The forecast API serves those saved runs. Live Supabase validation at
revision `0002_weekly_forecasting` verified 49 product results, 98 model results,
688 holdout points, and 188 future points. Five products had insufficient
history. Holt-Winters reported two evaluation convergence failures and one
future-refit convergence failure. The
[forecasting guide](../forecasting.md) documents the prototype choices for IE-1
review, with the shared analytical contract still pending.

## CENG-1 assortment implementation and replenishment handoff

Both 0/1 Knapsack solvers, the comparison CLI, revision
`0003_assortment_optimization` and the read API were verified on isolated
PostgreSQL 18 and on Supabase. The Supabase migration was applied on 2026-11-28.
Row counts and content hashes for the eight canonical and forecast tables
matched their live pre-migration values after the migration and demonstration.
`alembic check` found no pending schema changes.

Live optimization run `f20dfda3-800a-4428-b298-ffac89f6b534` used the
existing forecast run `a57bb067-66b5-442b-b49c-2a9072710bba`. SQL
verified 22 candidate snapshots, two results and 32 selection rows. Both
solvers selected the same 16 products, used all 20 assumed slot positions,
and scored 551.051347 forecast sales units, for a zero objective gap. The
result remains provisional pending IE-2 approval of the assortment inputs.
[Optimization guide](../optimization.md)

Both optimization endpoints matched the SQL results over the live connection.
Existing retail and forecasting endpoints passed their regression checks. All
36 backend tests passed separately.

The [IE-2 handoff](../contracts/ie2-contract.md#replenishment) describes which
identifiers and source values are available. The policy and approved output
format remain with IE-2.

## CENG-1 dashboard integration

Overview, Products & Data, Demand Forecast, and Assortment Optimization use the
FastAPI read API through the existing React dashboard. The supported views show
loading, empty, and retryable error states. Planning identifies the historical
forecast anchor and provisional optimization inputs. Replenishment, optional
Scenario Sandbox, and AI Analyst show their integration status.
[Frontend guide](../../frontend/README.md)

Live validation used the running Vite proxy and FastAPI against Supabase.
An isolated Chrome session checked 1280 px, 820 px, and 390 px layouts,
product selection, saved forecast metrics and series, assortment selections,
unfinished modules, and recovery after blocking API requests. The frontend
suite passed 18 tests, and the backend suite passed 37 tests. Type checking
and the production build passed.

## Phase 4.1 quality audit

Phase 4.1 audits the ETL, live results, and dashboard, and adds persisted
English/Turkish selection. It corrects the forecast empty state, chart
tooltip resizing, stock context, OpenAPI error documentation, and CSV
handling. Verification passed with 40 backend tests, 22 frontend tests, the
production build, and both locales in Chrome at 1280, 820, and 390 px.
QA-06 was resolved on Supabase at `0004_project_table_access`. Both client
roles were denied access to all 13 project tables, and FastAPI retained
access. The 12 canonical and analytical tables matched their pre-change
counts and content digests. The Data API toggle is a separate Dashboard
setting that remains to be confirmed. [Phase 4.1 audit](phase-4.1-quality-audit.md)

The 2026-12-01 acceptance follow-up corrected the Turkish forecast legend.
Product 155 now fits at 1280, 820, and 390 px in both languages. The isolated
Chrome retest also verified the 25-record filtered CSV export from page 2,
the Vite proxy from port 5174 to FastAPI on 8001, localized chart tooltips,
and bilingual loading, empty, error, and retry states. The Overview tooltip
resize regression check passed. All 40 backend tests, 22 frontend tests,
frontend type checking, the production build, and `git diff --check` passed.
[Final acceptance evidence](phase-4.1-quality-audit.md#final-acceptance-follow-up-2026-12-01)

## Phase 5.1 historical forecast integration

The IE-1 Report 4 experiment reproduced 25 eligible products and 325
product-weeks at each of two horizons. The corrected backend persisted
2,600 evaluation outcomes and 304 saved metric groups in isolated
PostgreSQL. The targeted follow-up increased the unchanged Holt optimizer's
evaluation budget and recovered all 68 missing evaluation predictions.
All 25 planning candidates now have 13 dated predictions and handoff inputs.
All 325 product-weeks per horizon support common scoring. The 25-product
planning forecast totals 3,048.72 units against 2,330 recorded units
(+30.85% bias). The
bilingual dashboard presents both protocols and the separate planning
series. Existing canonical, prototype and optimization rows matched their
pre-migration digests. All 59 backend tests, 23 frontend tests, TypeScript
checking, the production build and Alembic schema checks passed. The
migration and experiment await review before
shared Supabase execution. [Phase 5.1 audit](phase-5.1-forecasting-audit.md)

## Final integration

Supabase was upgraded from `0004` to `0006_final_planning` on 2026-12-20. The
saved Report 4 forecast `5a9a0a15-ffad-442e-8303-be4b3246d7b4` and IE-2 plan
`205e4b03-8d90-4a34-9327-79e233a4ff8c` were published without retraining. All
12 pre-existing data tables kept their row counts and content digests.
Connections request exact float output because Supabase rounds it by default,
which changed the forecast handoff fingerprint. The IE-2 plan and AI Analyst
are served through FastAPI and React. The Analyst needs `GEMINI_API_KEY`.

The explanation step and the ABC and dead-stock coverage of the
[IE-2 analyst prototype](../../modules/ie2/report4/llm/README.md) were added to the
shared AI Analyst. Supabase is at `0008_operator_slots`. A live Gemini
smoke test passed on 14 questions. The 12 data tables
that predate the final integration kept their content digests.

IE-2 approved the 32-slot allocation, `(s,S)` results and their cost and service
assumptions on 2026-12-20, as reported by the project team. Earlier sections of
this page record the state at the time of each phase.

## Next work

| Owner | Remaining work |
| --- | --- |
| IE-1 | Bias-reduction trial and Croston-type benchmark planned in Report 4, or a stated limitation in the final report. Choose which forecast metrics the final report quotes. |
| CENG-1 and CENG-2 | Evaluate the shared AI Analyst on a larger, unseen question set. |
| CENG-2 | Final system testing. Carry the documented [hold-out limitation](../../modules/scenario-engine/README.md#validation-and-limitations) into the final report. |
| CENG-1 | Final visual redesign. |
| All | Final report, presentation and demonstration rehearsal. |

[Roadmap](ceng1-roadmap.md) · [Open decisions](../decisions/open-decisions.md)
