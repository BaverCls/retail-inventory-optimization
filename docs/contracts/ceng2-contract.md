# CENG-2 Integration Contract

Status: Pending — interface details require owner/consumer confirmation.

Aligned to finalized Progress Report No. 1. CENG-2 owns the LLM-assisted analytical
component, Text-to-SQL implementation, system integration, and testing. CENG-1
provides prepared data, agreed analytical implementations, database management,
and supporting software connections. CENG-2's core implementation location is
coordinated with the team; this document does not mandate a new directory/service.

## LLM analyst

The analyst is read-only, explanatory, and non-autonomous. It may query approved
structured sales, forecast, optimization, and planning results and summarize or
explain them. It must not calculate forecasts, solve optimization models, or
autonomously change inventory decisions.

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Data access method | TBD |
| Required database tables/views | TBD |
| Structured output format | TBD |
| LLM provider | TBD |

## Text-to-SQL

Text-to-SQL is included in the finalized methodological scope, not an undecided
feature. Its implementation and final interface remain pending.

| Item | Agreement |
| --- | --- |
| Allowed database access | Read-only requirement; exact mechanism/scope TBD |
| Reporting views | TBD |

No database access is granted and no query-control mechanism is implemented by
this document. Agree permitted data/views, query validation, failure behavior,
and result handling with CENG-1 before connecting the analyst.

The [IE-2 SQLite prototype](../../modules/ie2/report4/llm/README.md) is available
for offline evaluation. Its read-only query executor checks the local table
allowlist during execution. Decisions on the common application's PostgreSQL
views and public analyst interface are now implemented for the curated study at
`POST /api/v1/analyst/query`. The existing Gemini provider returns a bounded
structured query plan. The backend compiles it to parameterized SQL over four
reporting views and executes under `retail_analyst_reader` in a read-only
transaction with a three-second SQL timeout and a maximum of 50 displayed rows.
The answer shows returned rows and their data source. Set `GEMINI_API_KEY` locally.

## System integration and testing

CENG-2 leads final integration/testing with component support from CENG-1 and
methodology/evaluation contributions from IE-1 and IE-2. Public interfaces,
shared data structures, and acceptance criteria must be coordinated before
changes. Preserve working frontend/backend/tests and use documented contracts
and adapters rather than rewriting other students' contributions.

## Optional / secondary scenario work

The following sections preserve prior planning. They are **not core commitments**
of the finalized report and do not define CENG-2's primary assignment. Their
continuation, ownership, scope, and integration require team reconfirmation.
The Scenario Sandbox tab shows saved, model-generated results through the read-only
`/api/v1/scenarios` routes; it does not run simulations.
Existing local scenario code may be migrated to `modules/scenario-engine/` with
minimal changes if retained; see [migration guidance](../../modules/scenario-engine/MIGRATION.md).

### Scenario engine

| Item | Agreement |
| --- | --- |
| Input | Proposed (CEN-2), pending team confirmation: calibrated parameters from `outputs/report4`, IE-2 inputs in `inputs/ie2` |
| Output | Proposed (CEN-2), pending team confirmation: `scenario_results.json`, `scenario_kpis.csv`, `scenario_products.csv`, `scenario_catalog.csv` in `outputs/report5` |
| Invocation method | Proposed (CEN-2), pending team confirmation: offline run (`python -m simulation.report5`); the backend only reads saved results through `GET /api/v1/scenarios` |
| Data source | Proposed (CEN-2), pending team confirmation: curated workbook. The read-only `simulation/database.py` adapter reconciled the workbook against isolated PostgreSQL. |

The saved JSON records input fingerprints for reproducibility. Group E uses the
paired IE-2 reorder thresholds and physical targets from the same input.
The July–August replay freezes the demand model, walk-away probability and
weekend spread at the June cutoff. The Jan–Aug calibration remains the input to
Report 5 and to the later, unadjusted hold-out.

### Historical replay rules

| Item | Agreement |
| --- | --- |
| Time step | TBD |
| Initial inventory | TBD |
| Lead time behavior | TBD |
| Stockout behavior | TBD |
| Replenishment behavior | TBD |

### Scenario metrics

| Item | Agreement |
| --- | --- |
| Service level | TBD |
| Lost sales | TBD |
| Dead stock | TBD |
| Average inventory | TBD |
| Profit/cost metrics | TBD |

### Experiment registry and parameter sweep

| Item | Agreement |
| --- | --- |
| Registry persistence | TBD |
| Required fields | TBD |
| Sweep parameters | TBD |
| Execution strategy | TBD |
| Main dashboard integration | TBD |

These names prescribe no formulas, schemas, or execution rules. If retained,
coordinate operational definitions with IE-2 and avoid duplicating simulation
logic or coupling internals directly to routes/database models.

## Core open decisions

- Final analyst input/output, invocation, error behavior, provider, and packaging.
- Permitted data/views, read-only access/query controls, and result persistence.
- Component handoffs and system-level evaluation/test acceptance criteria.

Optional scenario questions do not block the core data/forecasting/optimization,
replenishment, and LLM integration roadmap.
