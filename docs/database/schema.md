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

## Replenishment handoff

Recorded stock, slot capacity, unit prices and costs support IE-2's review.
Replenishment persistence depends on IE-2's approved output and requirements.
Operational assumptions and CENG-2 read access to approved analytical results
remain TBD in the [integration contracts](../contracts/).
