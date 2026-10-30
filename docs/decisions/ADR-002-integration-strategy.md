# ADR-002: Contracts and temporary mock adapters

Status: Accepted

## Context

CENG-1 must develop the platform while IE-1, IE-2, and CENG-2 develop independently.
Their current inputs, outputs, and invocation requirements are pending.

## Decision

Use explicit integration contracts and adapters. After a contract is agreed,
use a temporary mock provider if its real implementation is unavailable.

## Consequences

- Mocks must return clearly marked placeholders, never fake analytical algorithms.
- Real providers replace mocks at the adapter/composition boundary.
- External module internals remain encapsulated; backend and UI depend on public
  contracts rather than forecasting, optimization, or simulation implementation.
- Pending contracts remain `TBD`; reserved adapter files do not establish inputs,
  output fields, failure behavior, or callable mocks prematurely.
- Contract changes must be coordinated, documented, and validated with consumers.
