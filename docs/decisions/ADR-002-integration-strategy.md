# ADR-002: Contracts and temporary mock adapters

Status: Accepted

## Context

CENG-1 implements the data layer and IE-agreed forecasting/optimization software
while IE-1 defines/evaluates forecasting methodology, IE-2 formulates assortment
and replenishment planning, and CENG-2 develops LLM/Text-to-SQL and leads final
integration/testing. Responsibilities follow finalized Progress Report No. 1;
the contract/adapter strategy is unchanged. Detailed interfaces remain pending.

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
