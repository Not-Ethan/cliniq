# ADR-005: Python over Go for the Backend

## Status

Accepted

## Context

ClinIQ's backend is responsible for accepting article submissions, calling an LLM API to generate structured digests, persisting results to PostgreSQL, and serving a REST API. The choice of backend language significantly influences the ecosystem of libraries available, development velocity, and runtime characteristics.

Two strongly-typed, production-ready backend languages were considered:

1. **Python 3.12** with FastAPI, SQLAlchemy (async), Pydantic, and the OpenAI Python SDK.
2. **Go** with a framework such as Gin or Echo, `database/sql` or GORM, and a community OpenAI client library.

## Decision

We will use **Python 3.12** for the backend rather than Go.

## Rationale

- **LLM ecosystem maturity.** The OpenAI Python SDK is the official, feature-complete client library. It supports streaming, function calling, and structured output natively. Go's OpenAI clients are community-maintained and lag behind the official SDK in features and documentation.
- **Pydantic for validation.** Pydantic v2 (Rust-backed) provides fast, expressive runtime validation of LLM output (`DigestResult`) with field-level constraints (e.g., `confidence: float` in `[0.0, 1.0]`, `tags: list[str]` with min/max length). Implementing equivalent validation in Go requires verbose struct tags and manual error accumulation.
- **FastAPI productivity.** FastAPI's decorator-based routing, automatic OpenAPI generation, and native `async`/`await` support allow the full REST API surface to be defined in a small number of lines. The equivalent in Go requires more boilerplate.
- **Faster iteration for LLM prompt engineering.** Python's dynamic nature and REPL make it faster to experiment with prompt templates and parse LLM responses. Go's compile-then-run cycle slows down this exploratory work.
- **Async I/O.** Python's `asyncio` with `asyncpg` provides non-blocking database access compatible with FastAPI's async request handlers. Go's goroutines are also excellent for concurrency, but the advantage is not decisive for this I/O-bound workload.

## Consequences

**Positive:**
- Direct use of the official OpenAI Python SDK with full feature support.
- Pydantic models serve as both API schema and LLM output validation.
- Rich ecosystem: `pytest`, `httpx`, `ruff`, `mypy` for testing, linting, and type checking.
- FastAPI generates interactive API docs (`/docs`) automatically.

**Negative:**
- Python's GIL limits CPU-bound parallelism within a single process; mitigated by async I/O and the fact that the LLM call is the bottleneck, not CPU.
- Higher memory footprint per container compared to a statically compiled Go binary.
- Type safety relies on `mypy` (static analysis) and Pydantic (runtime); Go provides compile-time guarantees that Python cannot match.
