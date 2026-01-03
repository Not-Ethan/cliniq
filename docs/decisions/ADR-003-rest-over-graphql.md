# ADR-003: REST over GraphQL

## Status

Accepted

## Context

ClinIQ exposes two primary operations to its frontend:

1. `POST /articles` — ingest a new article and trigger the LLM digest pipeline.
2. `GET /digests` — list processed digests with optional filtering by specialty and pagination.

A GraphQL API was considered as an alternative to REST, given its flexibility in allowing clients to specify exactly which fields they need.

## Decision

We will use a **REST API** (via FastAPI) rather than GraphQL.

## Rationale

- **Query needs are fixed and simple.** The frontend has exactly two data-fetching patterns: a paginated list of digests and a single digest detail. There is no need for ad-hoc query composition, nested resource traversal, or field selection.
- **Lower implementation complexity.** A REST endpoint with FastAPI + Pydantic requires no additional schema definition language, no resolver layer, and no GraphQL runtime. The Pydantic models already serve as the schema.
- **Better understood by the target audience.** REST with JSON is universally understood and easily testable with `curl`, Postman, or browser DevTools. GraphQL requires tooling familiarity (e.g., Apollo Studio, GraphiQL).
- **FastAPI is optimized for REST.** FastAPI generates OpenAPI documentation automatically from Pydantic models and route definitions, providing a self-documenting API without additional effort.
- **No N+1 problem at this scale.** The digest list endpoint returns all relevant fields in a single query; there is no need for GraphQL's batching or DataLoader patterns.

## Consequences

**Positive:**
- Simple, cacheable HTTP endpoints with predictable URLs.
- Auto-generated OpenAPI (Swagger) docs at `/docs`.
- Straightforward integration testing with `httpx.AsyncClient`.
- No GraphQL-specific tooling required on the frontend (React Query with `fetch` is sufficient).

**Negative:**
- If the frontend evolves to require highly customized data shapes or real-time subscriptions, REST will require versioned endpoints or additional WebSocket infrastructure.
- Over-fetching is theoretically possible if the digest schema grows large; in practice, the current schema is compact enough that this is not a concern.
