# Database concepts

Intended database: PostgreSQL. Final dataset and database schema: **TBD**.
No tables, ORM entities, migrations, or database connection are created in this
skeleton. `/health` does not need PostgreSQL.

## Confirmed/core concepts

| Concept | Confirmed role | Fields / keys / relationships |
| --- | --- | --- |
| Product | Products are central to the retail system | TBD |
| Sale | Historical sales are central to the retail system | TBD |

Confirmed concepts do not yet define tables or columns. Dataset profiling and
team agreement must precede implementation.

## Candidate concepts

Inventory, ForecastResult, ForecastMetric, AssortmentResult,
ReplenishmentResult, ScenarioRun, ScenarioResult, and LLMQuery / AnalyticsQuery
are candidates only. Their need, granularity, ownership, retention, fields,
and relationships are **TBD**, pending module contracts. Do not automatically
create a table for each candidate.

## Decision Required

- Dataset, product scope, source identifiers, dates/time granularity, and units.
- Final common data schema, validation rules, and persistence relationships.
- Whether inventory is observed, inferred, simulated, or unavailable.
- Which analytical outputs and runs require storage, and who writes them.
- LLM access patterns, reporting views, and provenance representation.
- Lost-sales and dead-stock definitions and calculation ownership.
- Database driver/ORM and migration tooling after persistence requirements exist.

`lead_time`, `holding_cost`, `ordering_cost`, `safety_stock`, `reorder_point`,
`order_up_to_level`, and `shelf_capacity` are **not approved database fields**.
Their mention in project discussions must not silently establish attributes,
defaults, or business rules.

## Future implementation sequence

Dataset selection -> profiling -> agreed common data schema -> reviewed database
schema -> migrations and reproducible ingestion -> PostgreSQL.

Future pipeline: raw source -> validation -> cleaning -> transformation /
aggregation -> processed dataset -> PostgreSQL. See [data guidance](../../data/README.md).
