# Architectural principles

1. **Explicit contracts.** Contract documents are the integration source of truth.
   Record agreed changes before or alongside code; `TBD` means unresolved.
2. **Low coupling.** CENG-1 depends on public interfaces through adapters, never
   on another module's internal organization or algorithm.
3. **Clear ownership.** Keep CENG-1, IE-1, IE-2, and CENG-2 responsibilities separate.
4. **Mock-first integration.** Once contracts are defined, use clearly labeled
   placeholders while providers are unavailable. Never hide fake analytical
   algorithms inside mocks. Pending contracts do not justify guessed payloads.
5. **No duplicated domain logic.** Do not implement another student's algorithms
   in application services, UI, adapters, or reporting.
6. **Simple infrastructure.** Use a modular monorepo, a FastAPI application, a
   React frontend, and planned PostgreSQL. No distributed infrastructure, auth,
   orchestration, or cloud services without a demonstrated requirement.
7. **Reproducible data pipeline.** Preserve raw inputs and document/version
   transformations once the dataset and data schema are agreed.
8. **Distinguishable provenance.** Observed data, assumptions, simulations, and
   mocks must remain distinguishable. The provenance contract is **TBD**.
9. **Encapsulated evolution.** Module owners may change internals without
   changing CENG-1 while maintaining the agreed public contract. Coordinate
   breaking changes with all consumers and update documents and validation.
