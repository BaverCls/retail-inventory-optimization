# PostgreSQL data model

CENG-1 maintains four tables for the curated vending-machine 9561 snapshot.
The [workbook profile](../data/dataset-profile.md) verifies keys and coverage.
The [data dictionary](../data/data-dictionary.md) records source mappings,
types, and provenance.

| Table | Primary key | Relationships and purpose |
| --- | --- | --- |
| `products` | `product_id` | Source catalog with historical product names, categories and manufacturers |
| `visits` | `visit_id` | Machine ID, timestamp, interval and original operator totals |
| `slot_visits` | `(visit_id, slot_id)` | Many observations per visit and per product. Both source IDs are foreign keys. |
| `weekly_product_sales` | `(product_id, week_start)` | One derived Monday-based observation per product-week. Product ID is a foreign key. |

Primary-key indexes cover visit-to-slot joins and product weekly lookups.
`visits(visited_at, visit_id)` supports chronological and latest-visit access.
`slot_visits(product_id, visit_id)` supports product observation lookup.
Timestamps are timezone-free as in the workbook. Quantities use integers,
monetary values use `NUMERIC(18,4)`, and the workbook's binary flags use
booleans. QA flag text is nullable.

## Source and derived data

Products, visits, and slot observations preserve the curated source values.
Upstream imputation and corrections remain documented in the workbook and its
QA flags. Original visit totals and curated totals have distinct semantics.
Weekly rows are regenerated from slots and reconciled against both workbook
weekly controls before a load. Overview and product summaries aggregate these
weekly rows. ABC, workbook summaries, and weekly totals remain reporting
derivations or workbook controls, with no independent storage tables.

## Setup and lifecycle

Alembic revision `0001_retail_dataset` creates all four tables. Follow the
[backend setup](../../backend/README.md) to migrate an empty PostgreSQL database
then import the workbook. The loader replaces the dedicated dataset in one
transaction and checks counts before committing. PostgreSQL serializes concurrent
imports, and each API response reads a single repeatable snapshot.

## Forecast results

Revision `0002_weekly_forecasting` adds four tables.

| Table | Primary key | Purpose |
| --- | --- | --- |
| `forecast_runs` | `run_id` | UUID, UTC execution time, anchor week, horizon, holdout, and versioned run settings |
| `forecast_products` | `(run_id, product_id)` | Source coverage, input fingerprint, split cutoff, naive scale, and model preference |
| `forecast_models` | `(run_id, product_id, model)` | Evaluation and future fit settings, outcomes, reasons, and nullable MAPE/MASE |
| `forecast_values` | `(run_id, product_id, model, kind, week_start)` | Nonnegative fractional estimates and historical actuals for evaluation rows only |

Run, product-result, and model foreign keys make the stored predictions
traceable. The product/run index supports recent-result lookup. A deferred
catalog foreign key allows the existing atomic reload to replace and restore
product IDs while preserving saved runs. Removing a referenced product ID
fails the reload at commit. The forecasting service and canonical loader
coordinate on the products table to keep the source snapshot consistent.
See [weekly forecasting](../forecasting.md) for the run protocol.

## Historical forecast results

Revision `0005_report4_forecasting` adds a separate result family for
`report4-rolling-origin-v1`. The canonical and prototype tables keep their
existing structure and saved results.

| Table | Key | Stored content |
| --- | --- | --- |
| `report4_runs` | Run UUID | Protocol, machine, canonical input digest, evaluation and planning windows, pre-test visit, configuration, versions, coverage and observed baseline. |
| `report4_products` | Run and canonical product | Cohort and exclusion details, observed dates, initial MASE scale, both ABC labels and the fixed-origin planning handoff. |
| `report4_evaluations` | Run, product, horizon, model and target week | Origin week, recorded units, nullable prediction, training length, stockout flag, variant and requested/actual method outcomes. |
| `report4_metrics` | Run, horizon, model, scope and group key | Product and aggregate scores with counts and undefined-metric reasons. |
| `report4_planning_values` | Run, product and target week | Fixed-origin historical planning predictions, with the origin recorded by the parent run. |

The writer uses the canonical snapshot lock and appends all result tables
in one transaction. The deferred canonical product foreign key permits
same-catalog snapshot replacement and rejects a replacement missing a saved
product. The isolated migration enabled RLS without FORCE or permissive
policies on all five tables and revoked direct client and PUBLIC grants.
It rejects residual effective grants to `anon` or `authenticated` when those
roles exist. The owner can read and append results through the backend.
The earlier 0/1 Knapsack demo still resolves its source UUID from
`forecast_runs`. [Historical forecasting](../forecasting.md)

## Optimization results

Revision `0003_assortment_optimization` adds the four tables below.

| Table | Primary key | Purpose |
| --- | --- | --- |
| `optimization_runs` | `run_id` | UUID, UTC execution instant, implementation version, capacity, units, provenance, approval reference, optional source forecast and visit, exclusions, warnings, and objective gap |
| `optimization_candidates` | `(run_id, product_id)` | Shared input snapshot with product name, exact contribution and weight, and preferred source model when used |
| `optimization_results` | `(run_id, algorithm)` | One row per solver with status, objective, selected count, capacity measures, and runtime in nanoseconds |
| `optimization_selections` | `(run_id, algorithm, product_id)` | A unique selected candidate for each algorithm, enforced by keys to both the result and candidate |

Contributions use `NUMERIC(18,6)` and objective totals and differences use
`NUMERIC(24,6)`. Weights and budgets are discrete integers. The utilization
and relative gap ratios use floating-point values. Run metadata uses JSON
for source descriptions, exclusions, and warnings. Indexes support recent-run
reads and lookups by forecast and candidate references.

One transaction appends both comparisons. The forecast UUID is a foreign
key with the default restrictive deletion behavior. The observed visit ID
and time are snapshot values, so replacing visits during re-ingestion leaves
the recorded source reference and coefficients explainable. The deferred
catalog foreign key permits refreshes that restore the same product IDs
within one transaction. Removing a referenced ID fails at commit. The
comparison writer uses the same snapshot lock as the forecast writer.
[Optimization input and execution](../optimization.md)

## Project table access

Revision `0004_project_table_access` revokes client and `PUBLIC` grants
from the named project tables and `alembic_version`. It enables RLS without
forcing it on the owner. The migration runs as the project table owner and
works on PostgreSQL instances where Supabase client roles are absent.

In `public`, the migration owner's defaults no longer grant table
privileges to `anon` or `authenticated`. Keep the documented owner for
subsequent migrations and explicitly enable RLS on new project tables.
Downgrading this revision leaves access protections in place.
[QA-06 verification](../planning/phase-4.1-quality-audit.md#qa-06-remediation-and-verification)

## IE-2 plans and reporting views

Revision `0006_final_planning` adds `ie2_runs`. Each append-only row stores a
validated plan as JSON, its unique SHA-256 fingerprint and a foreign key to the
source `report4_runs` forecast.

Revision `0007_analyst_diagnostics` adds `ie2_product_diagnostics`, one row per
product of a published plan with ABC classes, slow-moving and dead-stock results.
It also adds the operator baseline to the `policies` view. Revision
`0008_operator_slots` adds the operator's slots to the `plans` view.

The `retail_reporting` schema exposes `sales`, `forecasts`, `plans`, `policies` and
`diagnostics`.
Only these views are granted to `retail_analyst_reader`, a role without login.
The analyst assumes it inside a read-only transaction.
[IE-2 contract](../contracts/ie2-contract.md) · [CENG-2 contract](../contracts/ceng2-contract.md)
