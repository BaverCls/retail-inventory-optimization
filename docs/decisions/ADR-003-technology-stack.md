# ADR-003: Base technology stack

Status: Accepted for the initial skeleton; database implementation and module
invocation choices remain provisional pending requirements.

## Decision

| Area | Stack |
| --- | --- |
| Frontend | React + Vite + TypeScript |
| Backend | Python + FastAPI |
| Database | PostgreSQL (planned, not yet connected) |
| Analytics | Primarily Python, owned by the relevant student |

## Reasons

Python supports direct integration with analytical and AI components. FastAPI
provides a small HTTP boundary with typed schemas and API documentation. React,
Vite, and TypeScript support the existing six-screen mock frontend as a
replaceable results/demonstration interface. PostgreSQL provides the intended
common relational data store. Finalized Progress Report No. 1 changes role/work
priorities, not these technology choices.

## Consequences

Keep platform and analytical dependencies separate. Begin with one backend and
one frontend, not a microservice topology. Avoid Kubernetes, Docker orchestration,
Redis, task queues, authentication, cloud infrastructure, and complex CI/CD unless
a real requirement appears. The stack does not select an LLM provider or ORM.
