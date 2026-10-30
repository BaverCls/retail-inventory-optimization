# Optional scenario-code migration guide

Status: Previous/optional work, retained for possible reuse. The finalized
Progress Report No. 1 assigns CENG-2 LLM-assisted analytics, Text-to-SQL, system
integration, and testing; it does not make scenario simulation its definitive
primary responsibility. Confirm continuation, scope, and ownership of scenario
work before treating this guide as a development commitment.

## Preserve existing work

If the team retains an existing local scenario implementation:

1. Inspect its layout, dependencies, tests, and behavior before restructuring.
2. Copy/adapt it into `modules/scenario-engine/` with minimal behavioral changes.
   Preserve working algorithms and tests; no rewrite is required.
3. Keep dependencies, usage instructions, and secret-free environment examples
   with the module. Internal organization may adapt to implementation needs.
4. Separate reusable logic from temporary scripts and machine-specific paths.
   Avoid a second independent sales-data copy unless technically necessary.
5. Agree public inputs/outputs, invocation, errors, and data access with consumers.
   Update the optional sections of [the CENG-2 contract](../../docs/contracts/ceng2-contract.md)
   before changing shared structures.
6. Use an input/output adapter to the common prepared data and structured results.
   Keep simulation internals independent of FastAPI routes, UI, and database models.
   Describe and coordinate necessary cross-area changes with affected owners.

Directories express responsibility boundaries, not rigid technical restrictions.
`scenario-engine` is not a Python import statement; confirm packaging/public
entry points rather than adding private imports or `sys.path` workarounds.
Do not move simulation logic into the backend merely to make integration easier.

## Rules still requiring confirmation

Do not infer time steps, initial inventory, lead-time behavior, stockouts,
replenishment timing, service level, lost sales, dead stock, sweep parameters,
or result persistence. Coordinate forecasting needs with IE-1 and formulation /
operational rules with IE-2. The precise optional contract remains **TBD**.

## Validation and integration

Preserve existing module behavior/tests, document dependencies, validate the
agreed public contract, and check that shared backend/frontend tests and builds
still pass. Integrate results into the existing optional scenario page only where
agreed. That page currently loads saved fixtures rather than executing an engine.

Preserve useful historical code without promoting optional work to mandatory
scope. See [module status](README.md) and the [core roadmap](../../docs/planning/ceng1-roadmap.md).
