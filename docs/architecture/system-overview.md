# System overview

Aligned to finalized Progress Report No. 1 as summarized in the realignment brief.
The existing modular monorepo uses FastAPI, a React prototype, and PostgreSQL.
This is a reproducible academic prototype for one
retail location and approximately 20–30 products, not a production deployment.

## Conceptual workflow

```text
Retail dataset (leading source: Conlon & Mortimer)
      |
CENG-1 data preprocessing
      |
PostgreSQL / prepared data
      |
CENG-1 forecast implementation (IE-1 methodology/evaluation)
      |
CENG-1 optimization implementation (IE-2 formulation)
      |
IE-2 replenishment formulation / planning (CENG-1 technical support as agreed)
      |
Structured analytical outputs
      |
CENG-2 LLM / Text-to-SQL integration and system testing
      |
Dashboard / final system
```

This is a conceptual collaboration/data flow, not a compulsory runtime order or
deployment topology. Modules may operate independently through public contracts.
Prefer direct Python integration where appropriate; REST/JSON remains an option
when an explicit service boundary is useful. Invocation details remain **TBD**.

## Responsibilities and existing workspaces

| Contributor / area | Responsibility |
| --- | --- |
| IE-1; `modules/ie1/` | Problem definition, literature review, forecasting methodology/evaluation |
| IE-2; `modules/ie2/` | Assortment formulation, replenishment planning, operational analysis |
| CENG-1; existing `backend/`, `frontend/`, `data/` and coordinated analytical implementation locations | Preprocessing, agreed forecasting/optimization software, database management, supporting infrastructure/results interface |
| CENG-2; main LLM implementation placement to be coordinated | LLM analytics, Text-to-SQL, system integration and testing |
| Existing `modules/scenario-engine/` and `/scenarios` prototype | Preserved optional/secondary scenario work; not CENG-2's definitive core assignment |

Directories identify responsibility areas, not rigid technical restrictions or
new service boundaries. Module owners may adapt internal structure and local
representations to dataset/model needs while preserving agreed interfaces.
No directory is moved or new analytical runtime layout finalized in this task.

CENG-1 implements IE-agreed mathematical methods rather than redefining them.
IE-2 retains replenishment planning; CENG-1 supports its agreed technical design.
CENG-2 owns LLM implementation and final integration/testing, with component-level
support from CENG-1 and the IE contributors.

## Layers and contracts

HTTP routes remain thin, schemas describe confirmed shapes, services orchestrate
application behavior, and models/db reserve persistence concerns. Analytical
implementations remain modular and independent of route/UI presentation.
Adapters connect agreed public interfaces rather than importing private internals.

1. Confirm IE methodology/formulation, data requirements, and public interfaces
   with the relevant owners and consumers.
2. Update [contract documents](../contracts/) before or alongside agreed changes.
3. Implement modular CENG-1 analytics and supporting data/persistence components;
   use explicit placeholders where an agreed dependency is still unavailable.
4. Validate real/mock providers against their agreed interfaces, without fake
   analytical algorithms hidden inside mocks.
5. CENG-2 integrates structured outputs into its read-only analyst and leads
   system integration/testing; connect approved outputs to the existing frontend.

The assortment adapter reads canonical slot assignments and saved forecasts
for the provisional CENG-1 comparison. Shared owner and consumer interfaces
are tracked in the [integration contracts](../contracts/).

## Data and persistence

Profile the reported `vv_snacks.parquet`, `vvi_all.parquet`, and
`product_data.parquet` files and verify `pos_id == 9561` before approving the data
dictionary. Then agree common data structures -> reproducible preprocessing ->
reviewed PostgreSQL schema/loading -> validation of counts and relationships.

Preserve raw originals; separate observed data, derived/model outputs, and
explicit operational assumptions. Database categories support products, sales,
prepared data, forecasts, optimization outputs, and relevant planning results;
actual tables/fields depend on profiling and integration requirements.
See [data guidance](../../data/README.md) and [database concepts](../database/schema.md).

## Existing frontend and optional scenarios

The six-screen React prototype is supporting demonstration infrastructure with
separate mock fixtures and responsive components. It is not a live analytical
system. Preserve pages, routing, charts, tests, and reusable components; replace
fixtures with agreed API/data loaders outside presentation as outputs stabilize.
Visual polish or new pages are not current priorities.

The retained health client and Vite `/api/health` proxy are local tooling and are
not mounted by the current demo. Backend `GET /health` reports liveness.
Historical data, forecasts, and assortment comparisons use PostgreSQL.
[Read API](../api/api-design.md)

Scenario Analysis and `modules/scenario-engine/` remain optional/experimental.
Existing local scenario code may be migrated with minimal changes if the team
reconfirms its use; preserve working tests and use a documented adapter. See
[the optional migration guide](../../modules/scenario-engine/MIGRATION.md).
Do not require scenario simulation, sweeps, or experiments for core completion.

See [methodology](../methodology.md), [principles](principles.md),
[status](../planning/status.md), and [roadmap](../planning/ceng1-roadmap.md).
