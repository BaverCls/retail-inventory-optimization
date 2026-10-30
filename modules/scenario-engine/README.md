# CENG-2 scenario engine

Owner: CENG-2. Reserved for scenarios, historical replay, simulation, parameter
sweeps, experiment/run registry, optional caching, comparison, and a related
planner/comparison interface if assigned. The interface and simulation rules
remain **TBD** in [the CENG-2 contract](../../docs/contracts/ceng2-contract.md).

## Migrating an existing implementation

1. Clone the shared repository after the team publishes it, then create your own
   branch. This bootstrap does not initialize a remote or create a commit.
2. Copy/adapt existing code into this directory, preserving its internal layout
   where possible. A rewrite is not required.
3. Add module-local dependencies (`pyproject.toml` or the existing dependency
   format), tests, usage instructions, and environment examples without secrets.
4. Agree a stable public entry point and input/output, error, invocation, and data
   access requirements with CENG-1 and relevant IE owners. Update the contract.
5. Keep simulation logic independent of FastAPI, CENG-1 routes, UI, and database
   internals. Expose the existing implementation through a thin wrapper if useful.
6. Validate the public contract with module tests. CENG-1 implements the adapter
   in `backend/app/integrations/scenario.py`, replacing an agreed mock if present.

`scenario-engine` is the ownership directory, not a Python import statement.
CENG-2 chooses its distribution/import package (or justified REST boundary).
Use package installation/public entry points rather than `sys.path` changes or
imports of private implementation files. Keep dependencies separate until
runtime compatibility is confirmed; do not inject them into the backend blindly.

Public signatures, persistence, run fields, metrics, replay rules, initial
inventory, lead times, stockouts, replenishment behavior, sweep execution, and
planner/comparison UI integration all remain **TBD**. CENG-1 must not duplicate
the engine to compensate for incomplete integration.
