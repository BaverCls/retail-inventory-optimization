# CENG-2 Scenario Engine Migration Guide

This directory is the primary working area for the CENG-2 student.

CENG-2 owns the internal implementation of:

- historical replay
- what-if scenario simulation
- parameter sweep
- experiment/run management
- scenario metrics
- result caching or job execution if required
- scenario comparison logic

The CENG-2 student may already have an existing local implementation.

The goal is to migrate and adapt that implementation into this directory without unnecessarily rewriting working code.

## Migration Principles

1. Preserve existing working CENG-2 logic where possible.

2. Move or adapt CENG-2 implementation primarily under:

   `modules/scenario-engine/`

3. Do not move simulation/domain logic into the CENG-1 backend merely to make integration easier.

4. Internal organization inside this module may be changed as needed for the CENG-2 implementation.

5. The internal structure of the scenario engine is owned by CENG-2.

6. CENG-1 should interact with the scenario engine through a documented public contract or adapter.

7. Before creating or changing shared input/output structures, review:

   `docs/contracts/ceng2-contract.md`

8. If the contract is still marked TBD, do not invent final domain rules.

9. Simulation rules such as the following must not be silently assumed:

   - initial inventory
   - lead time behavior
   - stockout behavior
   - lost-sales definition
   - service-level definition
   - dead-stock definition
   - replenishment timing

10. Domain decisions that depend on IE-1 must remain pending until coordinated with the team.

## Shared Data

The project intends to use a common CENG-1 data layer where practical.

Avoid maintaining a second independent copy of the same sales dataset unless technically necessary.

The final shared data format is not yet confirmed.

Adapt the scenario engine through an input adapter when necessary instead of coupling its internal logic directly to the database schema.

Conceptually:

Common Sales Data
        ↓
CENG-2 Input Adapter
        ↓
Scenario Engine
        ↓
Scenario Result
        ↓
CENG-1 Integration Adapter

## Existing Local Code

When migrating existing CENG-2 code:

- inspect it before restructuring
- preserve working tests and algorithms
- document its dependencies
- move it into this module with minimal behavioral changes
- separate reusable simulation logic from temporary local scripts
- avoid modifying CENG-1 frontend/backend unless integration requires it

If integration requires changes outside this module, describe those changes before implementing them.

## Validation

After migration:

- existing CENG-2 behavior should still work
- existing tests should pass
- new dependencies should be documented
- CENG-1 application should still build and test successfully
- no unresolved domain rule should have been silently introduced

## Integration

Once the CENG-2 public input/output contract is confirmed:

1. Update `docs/contracts/ceng2-contract.md`.
2. Expose a stable entry point from this module.
3. Add the required CENG-1 adapter.
4. Integrate scenario results with the main application only where agreed.

CENG-2 remains responsible for the scenario engine's internal simulation behavior.