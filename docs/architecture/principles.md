# Architectural principles

1. **Explicit contracts.** The finalized report governs scope/methodology/roles;
   contract documents govern agreed interfaces. Coordinate shared data and public
   interface changes with affected owners before implementation; `TBD` is unresolved.
2. **Low coupling.** Components depend on public interfaces through adapters,
   never on another module's private organization or algorithm.
3. **Clear ownership.** IE-1 leads forecasting methodology/evaluation; IE-2 leads
   assortment formulation, replenishment planning, and operational analysis;
   CENG-1 implements preprocessing, agreed forecasting/optimization, and database
   management; CENG-2 leads LLM/Text-to-SQL, system integration, and testing.
4. **Mock-first integration.** Once contracts are defined, use clearly labeled
   placeholders while providers are unavailable. Never hide fake analytical
   algorithms inside mocks. Pending contracts do not justify guessed payloads.
5. **Agreed methods, no unnecessary rewrites.** CENG-1 implements IE-agreed methods
   without redefining their mathematics. Keep real analytics modular, out of UI
   and translation adapters. Preserve existing contributions instead of duplicating
   or unnecessarily rewriting them.
6. **Simple infrastructure.** Use a modular monorepo, a FastAPI application, a
   React frontend, and planned PostgreSQL. No distributed infrastructure, auth,
   orchestration, or cloud services without a demonstrated requirement.
7. **Reproducible data pipeline.** Preserve raw inputs and document/version
   transformations once the dataset and data schema are agreed.
8. **Distinguishable provenance.** Observed, derived/model-generated, assumed /
   scenario, and mock data remain distinguishable. Operational assumptions may
   fill gaps transparently; provenance representation is **TBD** after profiling.
9. **Encapsulated evolution.** Module owners may change internals without
   changing consumers while maintaining the agreed public contract. Coordinate
   breaking changes with all consumers and update documents and validation.
10. **Academic feasibility.** Preserve the six-screen frontend as supporting
    infrastructure. Scenario analysis is optional/secondary unless reconfirmed.
    The core contribution is an integrated, reproducible application of established
    methods, not novel optimization theory or production UI/deployment complexity.
