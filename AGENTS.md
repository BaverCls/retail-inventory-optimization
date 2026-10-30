# Repository instructions

## Role boundaries

- The primary developer is CENG-1: common database, pipeline, backend/API,
  main dashboard, reporting, and integration adapters.
- IE-1 owns forecasting, assortment/shelf optimization, and replenishment.
- IE-2 owns the LLM analyst and natural-language analytics.
- CENG-2 owns simulation/replay, scenarios, sweeps, experiments, and comparison.
- Preserve these boundaries. Do not implement another student's domain module
  unless explicitly instructed. Do not duplicate analytical logic in mocks or UI.

## Domain and contracts

- Never invent inventory rules, data columns, business parameters, or defaults.
- `TBD` and `Decision Required` mean unresolved; recommendations are not decisions.
- `docs/contracts/` is the integration source of truth. Update the applicable
  document with any public contract change; coordinate changes with consumers.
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
- Do not create commits, remotes, pushes, or deployment as part of this bootstrap.
