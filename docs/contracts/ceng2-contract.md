# CENG-2 Integration Contract

Status: The analyst interface is implemented and smoke-tested with live Gemini.
CENG-2 sign-off and a formal evaluation remain open.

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
| Input | `question`, 1 to 500 characters |
| Output | `status`, `view`, `columns`, `rows`, `truncated` and `explanation` |
| Invocation method | `POST /api/v1/analyst/query`, used by the AI Analyst page |
| Data access method | The provider returns a structured query plan. The backend validates it and compiles parameterized SQL. The model does not supply SQL text. |
| Written explanation | A second Gemini call explains the returned rows in the language of the question. The backend withholds it when a number is not in the rows or the question. The check covers numbers, not wording. |
| Required database tables/views | The five `retail_reporting` views below |
| Structured output format | `status` is `ok`, `not_configured`, `provider_error`, `data_unavailable` or `unsupported` |
| LLM provider | Gemini, configured with `GEMINI_API_KEY` and optionally `GEMINI_MODEL` |

## Text-to-SQL

Text-to-SQL is included in the finalized methodological scope.

| Item | Agreement |
| --- | --- |
| Allowed database access | Read-only transaction under `retail_analyst_reader`, three-second timeout, at most 50 displayed rows |
| Reporting views | `sales`, `forecasts`, `plans`, `policies`, `diagnostics` |

The views cover weekly sales, the latest saved planning forecast, the latest
published IE-2 plan with the operator baseline, and IE-2's test-period ABC,
slow-moving and dead-stock results. Scenario Sandbox results, visit records and
lost sales per product are outside their scope.

The explanation step is adapted from the [IE-2 SQLite prototype](../../modules/ie2/report4/llm/README.md),
which IE-2 evaluated with Gemini on 22 reference questions. That evaluation does
not cover the shared application, which uses a different query interface. The
prototype remains available offline.

On 2026-12-20 the shared application was checked live with `gemini-3.1-flash-lite`
on 14 English and Turkish questions. All 14 returned the expected data or refusal
after the query rules were corrected on the same questions, so this is a smoke
test and not an accuracy estimate.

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

These rows describe the existing [implementation](../../modules/scenario-engine/simulation/replay.py),
which remains subject to team confirmation.

| Item | Agreement |
| --- | --- |
| Time step | Daily between recorded service events |
| Initial inventory | Shelf stock recorded at the first event |
| Lead time behavior | None; recorded end stock applies at each service event |
| Stockout behavior | Substitution or walk-away under the calibrated demand model |
| Replenishment behavior | Every slot is restored to the stock the operator recorded |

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

- Evaluation of the shared application on a larger, unseen question set.
- Whether the analyst should cover Scenario Sandbox results.
- System-level test cases and acceptance criteria.

Optional scenario questions do not block the core data/forecasting/optimization,
replenishment, and LLM integration roadmap.
