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

Migration, repeat ingestion, counts, and read API responses were verified in
an isolated local PostgreSQL 18 cluster. See the [backend setup](../../backend/README.md)
for reproduction and the separate automated suite.

## Frontend prototype

Overview, Products & Data, Planning, and AI Analyst use standalone fixtures.
The optional Scenario Sandbox loads saved fixtures within Planning. Frontend
API integration and analytical output handling are future work.

## Next work

IE-1 confirms forecasting configuration and evaluation details. IE-2 confirms
assortment and replenishment inputs and rules. The team still needs to agree
analytical result contracts, then connect the frontend and carry out CENG-2
LLM/Text-to-SQL and system integration. See the [roadmap](ceng1-roadmap.md)
and [open decisions](../decisions/open-decisions.md).
