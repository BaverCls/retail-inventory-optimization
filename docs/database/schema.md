# Database concepts

Owner: CENG-1 database management. Intended database: PostgreSQL.
Final schema and data dictionary: **TBD after direct dataset profiling and
model/integration confirmation**. No tables, ORM entities, migrations, loading
pipeline, or database connection are implemented; `/health` needs no database.

## Source and scope

The leading source is the Conlon & Mortimer replication package, targeting
`pos_id == 9561` and approximately 20–30 products. Reported visits, slot inventory,
capacity, refill targets, additions, sales, spoilage, prices/costs, and product
categories must be verified against `vv_snacks.parquet`, `vvi_all.parquet`, and
`product_data.parquet`. See [data guidance](../../data/README.md).
These descriptions are not approved column definitions or relationship keys.

## Likely storage categories

| Category | Role | Schema status |
| --- | --- | --- |
| Product information | Identify the working assortment and available product attributes | TBD |
| Historical sales | Preserve validated product-level observations | TBD |
| Cleaned/prepared data | Support reproducible transformations and agreed model inputs | TBD |
| Forecast outputs/evaluation | Store agreed Holt-Winters/Gradient Boosting results where required | TBD |
| Optimization outputs | Store agreed Knapsack results/comparisons where required | TBD |
| Relevant planning results | Support IE-2 replenishment planning and operational analysis | TBD |
| Read-only analytical views/results | Support CENG-2 LLM/Text-to-SQL access to approved structured outputs | TBD |

Categories are not tables. Product and Sale remain core concepts, but their
fields/keys/relationships are unconfirmed. Inventory representation, forecast
metrics, assortment/replenishment results, and analytical-query persistence are
candidates subject to need. ScenarioRun/ScenarioResult and experiment storage
belong to optional scenario work and are not mandatory schema requirements.

## Observations, derivations, and assumptions

Keep observed records distinct from derived values, model outputs, and assumed
operational inputs. Missing costs, lead times, shelf dimensions, safety stock, or
lost-sales penalties may be represented as explicit reviewed assumptions. Their
provenance and parameter representation remain to be agreed, not hardcoded.

Names such as `lead_time`, `holding_cost`, `ordering_cost`, `safety_stock`,
`reorder_point`, `order_up_to_level`, and `shelf_capacity` describe possible
planning needs, not approved permanent columns or numeric defaults. The agreed
`(s,S)` policy does not finalize parameter formulas or a persistence schema.

## Implementation sequence

Profile source and target location -> validate dictionary/common structures with
IE owners -> design reproducible preprocessing and reviewed PostgreSQL schema ->
implement/load -> validate counts, relationships, units, and provenance.

Confirm persistence granularity, output writers, retention, and reporting views
with CENG-1, IE-1/IE-2, and CENG-2 before implementation. CENG-2's analyst must use
agreed read-only access; this requirement is not a configured database permission.
Driver/ORM/migration tooling remains a later implementation decision.
