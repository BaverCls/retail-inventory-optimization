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

## Later analytical results

Recorded slot capacities, unit prices, costs, and stock support IE-2's review
of inputs. Assortment and replenishment outputs require agreed contracts,
persistence needs and writers.
Operational assumptions and CENG-2 read access to approved analytical results
remain TBD in the [integration contracts](../contracts/).
