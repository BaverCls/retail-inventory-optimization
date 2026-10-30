# ADR-001: Modular monorepo

Status: Accepted

## Context

Multiple students own separate modules but need shared infrastructure,
integration contracts, an understandable Git workflow, and a final demonstration.

## Decision

Use a modular monorepo: CENG-1 owns `backend/`, `frontend/`, and the common data
and documentation areas; IE-1, IE-2, and CENG-2 own their directories in `modules/`.

## Reasons

- Easier shared integration and Git collaboration.
- Clear module ownership for students and AI-assisted development.
- Easier final demonstration and lower deployment complexity.

## Consequences

Modules remain separate even though they share a repository. Public contracts
and repository-wide conventions are required. A shared checkout is not
permission to rewrite another student's internals.
