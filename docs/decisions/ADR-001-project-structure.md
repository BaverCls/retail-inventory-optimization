# ADR-001: Modular monorepo

Status: Accepted

## Context

Multiple students own separate modules but need shared infrastructure,
integration contracts, an understandable Git workflow, and a final demonstration.

## Decision

Use a modular monorepo: CENG-1 owns `backend/`, `frontend/`, and the common data
infrastructure; `modules/ie1/` and `modules/ie2/` support their respective
methodology/formulation contributions. CENG-1 also implements agreed analytical
methods; CENG-2 owns LLM/Text-to-SQL, system integration, and testing.

Responsibility descriptions are aligned to finalized Progress Report No. 1;
the monorepo decision is unchanged. Keep `modules/scenario-engine/` as preserved
optional work, not CENG-2's definitive core workspace. Analytical/LLM packaging
locations can be coordinated without restructuring this repository now.

## Reasons

- Easier shared integration and Git collaboration.
- Clear module ownership for students and AI-assisted development.
- Easier final demonstration and lower deployment complexity.

## Consequences

Modules remain separate even though they share a repository. Public contracts
and repository-wide conventions are required. A shared checkout is not
permission to rewrite another student's internals.
