# ClinIQ — Implementation Plan

## Task 1: Setup + Database Layer
**Depends on:** None
**Description:** Initialize the project environment and implement the database layer. Create the Python virtual environment, install all backend dependencies via `pip install -e ".[dev]"`, spin up PostgreSQL via Docker Compose stub, and implement the SQLAlchemy async models (`Article`, `Digest`) along with the async engine/session factory in `database.py`.
**Deliverables:**
- `backend/pyproject.toml` (fully configured with deps, ruff, mypy)
- `backend/mypy.ini`
- `backend/app/models.py`
- `backend/app/database.py`
- `docker-compose.yml` (postgres service, backend stub)

---

## Task 2: LLM Digest Pipeline
**Depends on:** Task 1 (models and database layer must exist)
**Description:** Implement the OpenAI prompt chain in `llm.py`. The pipeline accepts raw article text, calls the OpenAI API with a structured prompt, and returns a validated Pydantic model containing a 3-sentence clinical summary, a confidence score (0–1), and 3–5 specialty tags. Use `openai>=1.0` async client with JSON mode output.
**Deliverables:**
- `backend/app/llm.py`
- `backend/app/schemas.py` (Pydantic v2 request/response models including `DigestResult`)

---

## Task 3: REST API + Idempotent Ingestion
**Depends on:** Task 1, Task 2 (schemas and LLM pipeline required)
**Description:** Wire up the FastAPI application with the three required endpoints (`POST /articles`, `GET /digests`, `GET /digests/{id}`). Implement idempotent ingestion by hashing the article URL on ingest; duplicates return `200` with the existing digest. Add query-parameter filtering by specialty and date range to `GET /digests`. Register routers and enable auto-generated OpenAPI docs.
**Deliverables:**
- `backend/app/main.py`
- `backend/app/routers/articles.py`

---

## Task 4: Tests + CI Pipeline
**Depends on:** Task 3 (API endpoints must exist to integration-test)
**Description:** Write pytest + httpx integration tests covering all three endpoints, the idempotency check, and filter queries. Configure GitHub Actions with two jobs: (1) ruff, mypy, pytest on every push/PR; (2) Docker image build and smoke test. Add `backend/Dockerfile` and wire the backend service into `docker-compose.yml`.
**Deliverables:**
- `backend/tests/test_api.py`
- `backend/Dockerfile`
- `.github/workflows/ci.yml`
- Updated `docker-compose.yml` (backend service added)

---

## Task 5: React Frontend
**Depends on:** Task 3 (API shape must be finalised)
**Description:** Scaffold the Vite + React 18 + TypeScript frontend. Implement the card-grid browse view with `DigestCard`, the `FilterBar` (specialty + date controls), and the `DetailDrawer` (full summary, tags, source metadata). Wire data fetching through a `useDigests` React Query hook that calls `GET /digests` with active filter params.
**Deliverables:**
- `frontend/package.json`
- `frontend/index.html`
- `frontend/vite.config.ts`
- `frontend/src/main.tsx`
- `frontend/src/App.tsx`
- `frontend/src/components/DigestCard.tsx`
- `frontend/src/components/FilterBar.tsx`
- `frontend/src/components/DetailDrawer.tsx`
- `frontend/src/hooks/useDigests.ts`

---

## Task 6: Docker Integration + ADRs
**Depends on:** Task 4, Task 5 (all services implemented)
**Description:** Complete the Docker Compose setup to run both the backend and frontend in containers together. Verify the full stack starts cleanly with `docker compose up --build`. Add the five Architecture Decision Records under `docs/decisions/`.
**Deliverables:**
- Updated `docker-compose.yml` (frontend service added, env var wiring)
- `.env.example`
- `docs/decisions/ADR-001-monolith-over-microservices.md`
- `docs/decisions/ADR-002-vite-react-over-nextjs.md`
- `docs/decisions/ADR-003-rest-over-graphql.md`
- `docs/decisions/ADR-004-compose-over-kubernetes.md`
- `docs/decisions/ADR-005-python-over-golang.md`
