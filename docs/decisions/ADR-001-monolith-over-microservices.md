# ADR-001: Monolith over Microservices

## Status

Accepted

## Context

ClinIQ is a clinical content digest engine built by a small team for internal use by healthcare professionals (HCPs). The system ingests articles, runs them through an LLM pipeline, and exposes the digests via a REST API consumed by a React frontend.

The core functionality consists of two operations: ingesting and processing articles (write path) and querying processed digests (read path). These could theoretically be split into separate microservices, one for ingestion and one for querying.

However, the project scope is well-defined, the team is small, and the two operations share the same database schema and Pydantic models. There is no independent scaling requirement between ingest and query at this stage.

## Decision

We will use a single FastAPI service (monolith) rather than splitting ingest and query into separate microservices.

All routes — both `POST /articles` for ingestion and `GET /digests` for retrieval — are handled by the same FastAPI application process. The database models, schemas, and LLM client are shared within a single Python package.

## Consequences

**Positive:**
- Simpler deployment: one container, one process, one codebase to maintain.
- No inter-service network latency or distributed tracing overhead.
- Shared Pydantic models and SQLAlchemy ORM across ingest and query, reducing duplication.
- Easier local development: `uvicorn app.main:app --reload` starts everything.
- Lower operational complexity (no service mesh, no gRPC contracts, no versioned API between services).

**Negative:**
- If ingest becomes CPU-bound (e.g., heavy LLM preprocessing), it shares resources with query traffic; mitigation is to use async I/O and offload blocking work to a task queue.
- Horizontal scaling requires scaling the entire service rather than just the write or read path; acceptable given current load profile.
- Should the project grow significantly, extracting an ingest worker into a separate service is straightforward given the clean interface boundaries already defined.
