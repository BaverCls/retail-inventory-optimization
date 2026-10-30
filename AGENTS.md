# Repository instructions

## Role boundaries

- CENG-1 primarily owns `backend/`, `frontend/`, `data/`, and system integration:
  common database, pipeline, backend/API, main dashboard, reporting, and adapters.
- IE-1 primarily works in `modules/ie1/`: forecasting, assortment/shelf
  optimization, and replenishment.
- IE-2 primarily works in `modules/ie2/`: LLM analyst and natural-language analytics.
- CENG-2 primarily works in `modules/scenario-engine/`: simulation/replay,
  scenarios, sweeps, experiments, and comparison.
- These directories define responsibility boundaries, not rigid technical
  restrictions. Coordinate changes spanning ownership areas with affected owners.
- Module owners may adapt internal organization, local data representations,
  and implementation to their dataset/model needs while preserving agreed public
  contracts and respecting unresolved domain decisions.
- Preserve these boundaries. Do not implement another student's domain module
  unless explicitly instructed. Do not duplicate analytical logic in mocks or UI.

## Domain and contracts

- Never invent inventory rules, data columns, business parameters, or defaults.
- `TBD` and `Decision Required` mean unresolved; recommendations are not decisions.
- `docs/contracts/` is the integration source of truth. Update the applicable
  document with any public contract change.
- Coordinate changes to shared contracts, common data structures, and cross-module
  interfaces with affected owners and consumers before making them. Update the
  relevant documentation and validation alongside agreed changes.
- Keep pending contracts pending until owners confirm them. Do not infer fields.
- Distinguish observed, assumed, simulated, and mock data explicitly.

## Architecture and quality

- Prefer simple, modular code, clear names, and low coupling. Avoid premature
  abstractions, unnecessary infrastructure, and new frameworks without need.
- Routes handle HTTP; services hold CENG-1 application logic; integrations adapt
  public contracts. Never import another module's private implementation.
- Use obvious placeholder mocks once contracts are agreed; no fake algorithms.
- Keep frontend presentation replaceable for Google Stitch designs; API access
  stays outside presentation components.
- Add tests for meaningful behavior and run relevant validation after changes.
- Backend: `.\.venv\Scripts\python.exe -m pytest backend/tests` from root.
- Frontend: `npm.cmd run typecheck` and `npm.cmd run build` in `frontend/`.

## Security and collaboration

- Never commit API keys, database passwords, secrets, or `.env`; use environment
  variables. `.env.example` contains safe placeholders only.
- Keep large/raw data out of Git; never manually modify source dataset files.
- CENG-2 may migrate existing code into `modules/scenario-engine/`. Preserve
  its implementation where possible and integrate with an adapter, not a rewrite.
- Preserve other students' existing implementations as well; do not unnecessarily
  rewrite their modules. Shared integration uses documented contracts and adapters.
- Do not create commits, remotes, pushes, or deployment as part of this bootstrap.
