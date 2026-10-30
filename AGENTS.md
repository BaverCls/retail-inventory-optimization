# Repository instructions

## Role boundaries

- Finalized Progress Report No. 1 governs scope, methodology, and responsibilities;
  see `docs/methodology.md` and `docs/planning/ceng1-roadmap.md`.
- CENG-1 implements preprocessing, the data pipeline, agreed forecasting and
  optimization methods, database management, and supporting software. Existing
  `backend/`, `frontend/`, and `data/` remain useful platform workspaces.
- IE-1 leads problem definition, literature review, forecasting methodology, and
  forecasting evaluation, primarily using `modules/ie1/` for its contributions.
- IE-2 leads assortment formulation, replenishment planning, and operational
  performance analysis, primarily using `modules/ie2/` for its contributions.
- CENG-2 owns LLM-assisted analytics, Text-to-SQL, system integration, and testing.
  Its implementation placement is coordinated with the team; do not treat
  `modules/scenario-engine/` as its definitive primary workspace.
- Scenario analysis and `modules/scenario-engine/` are preserved optional /
  secondary work, subject to reconfirmation, not mandatory core deliverables.
- These directories define responsibility boundaries, not rigid technical
  restrictions. Coordinate changes spanning ownership areas with affected owners.
- Module owners may adapt internal organization, local data representations,
  and implementation to their dataset/model needs while preserving agreed public
  contracts and respecting unresolved domain decisions.
- CENG-1 implements agreed IE methodology; it must not independently redefine
  mathematical methods or take over IE-2 replenishment planning. CENG-2 retains
  LLM implementation and final system-integration/testing responsibility.

## Domain and contracts

- Never invent inventory rules, data columns, business parameters, or defaults.
- `TBD` and `Decision Required` mean unresolved; recommendations are not decisions.
- `docs/contracts/` is the integration source of truth. Update the applicable
  document with any public contract change.
- Coordinate changes to shared contracts, common data structures, and cross-module
  interfaces with affected owners and consumers before making them. Update the
  relevant documentation and validation alongside agreed changes.
- Keep pending contracts pending until owners confirm them. Do not infer fields.
- Confirmed methodological scope is Holt-Winters and Gradient Boosting;
  capacity-constrained Knapsack with Greedy and Dynamic Programming; and an
  `(s,S)` replenishment policy. Implementation settings, formulas, and unresolved
  parameter rules still require the relevant IE owner's confirmation.
- The leading dataset is the Conlon & Mortimer replication package, targeting
  `pos_id == 9561` and approximately 20–30 products. Profile the actual files
  before treating reported fields as verified or finalizing a schema.
- Distinguish observed, derived/model-generated, assumed/scenario, and mock data.
  Assumptions may fill missing operational values only when explicit and reviewed.
- LLM/Text-to-SQL is read-only, explanatory, and non-autonomous: no forecasting,
  optimization solving, or autonomous inventory changes through the analyst.

## Architecture and quality

- Prefer simple, modular code, clear names, and low coupling. Avoid premature
  abstractions, unnecessary infrastructure, and new frameworks without need.
- Routes handle HTTP; services hold application logic; integrations adapt public
  contracts. Keep analytical implementations modular, separate from routes and
  presentation. Never import another module's private implementation.
- Use obvious placeholder mocks once contracts are agreed; no fake algorithms.
- Preserve the existing six-screen mock frontend as supporting demonstration
  infrastructure. Prioritize data and analytical implementation over visual
  polish; do not expand pages, authentication, admin, or settings in this task.
- Do not add methods or infrastructure beyond the approved academic scope.
- Add tests for meaningful behavior and run relevant validation after changes.
- Backend: `.\.venv\Scripts\python.exe -m pytest backend/tests` from root.
- Frontend: `npm.cmd run typecheck` and `npm.cmd run build` in `frontend/`.

## Security and collaboration

- Never commit API keys, database passwords, secrets, or `.env`; use environment
  variables. `.env.example` contains safe placeholders only.
- Keep large/raw data out of Git; never manually modify source dataset files.
- Existing local scenario code may still be migrated into
  `modules/scenario-engine/` if the team retains that optional work. Preserve
  working implementations and tests; use adapters rather than rewriting them.
- Preserve other students' existing implementations as well; do not unnecessarily
  rewrite their modules. Shared integration uses documented contracts and adapters.
- Keep `main` stable and use simple feature branches for isolated work. Do not
  create branches, commits, remotes, pushes, or deployment in this realignment task.
