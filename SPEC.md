# ClinIQ — Technical Specification

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend language | Python 3.12 |
| Backend framework | FastAPI |
| Data validation | Pydantic v2 |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2 (async) |
| LLM integration | OpenAI Python SDK (`openai>=1.0`) |
| Frontend language | TypeScript |
| Frontend framework | React 18 (Vite) |
| Data fetching | React Query (TanStack Query v5) |
| Linting (Python) | ruff |
| Type checking (Python) | mypy |
| Testing | pytest + httpx |
| Containerization | Docker + Docker Compose |
| CI/CD | GitHub Actions |

---

## Features

1. **LLM Digest Pipeline** — Sends raw article text through an OpenAI prompt chain; returns a 3-sentence clinical summary, confidence score, and 3–5 specialty tags as validated JSON.
2. **Specialty-Aware REST API** — Three endpoints (`POST /articles`, `GET /digests`, `GET /digests/{id}`) with query-parameter filtering by specialty and date range; auto-generated OpenAPI docs.
3. **React Browse & Filter UI** — Card grid of digests with a filter bar (specialty, date); clicking a card opens a detail drawer with the full summary, tags, and source metadata.
4. **Idempotent Ingestion** — Article URL is hashed on ingest; duplicates return `200` with the existing digest instead of re-running the LLM pipeline.
5. **CI Pipeline** — GitHub Actions runs ruff, mypy, and pytest on every push/PR; a second job builds and smoke-tests the Docker image.

---

## File & Folder Structure

```
cliniq/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, router registration
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── models.py          # SQLAlchemy ORM models
│   │   ├── database.py        # Async engine, session factory
│   │   ├── routers/
│   │   │   └── articles.py    # POST /articles, GET /digests, GET /digests/{id}
│   │   └── llm.py             # OpenAI prompt chain, digest extraction
│   ├── tests/
│   │   └── test_api.py        # pytest + httpx integration tests
│   ├── Dockerfile
│   ├── pyproject.toml         # ruff + mypy config, dependencies
│   └── mypy.ini
├── frontend/
│   ├── src/
│   │   ├── main.tsx           # React entry point
│   │   ├── App.tsx            # Root component, routing
│   │   ├── components/
│   │   │   ├── DigestCard.tsx # Individual digest card
│   │   │   ├── FilterBar.tsx  # Specialty/date filter controls
│   │   │   └── DetailDrawer.tsx # Expanded digest detail view
│   │   └── hooks/
│   │       └── useDigests.ts  # React Query fetch hooks
│   ├── index.html
│   ├── vite.config.ts
│   └── package.json
├── docker-compose.yml         # backend + postgres services
├── .github/
│   └── workflows/
│       └── ci.yml             # lint, type-check, test, image build
└── docs/
    └── decisions/
        ├── ADR-001-monolith-over-microservices.md
        ├── ADR-002-vite-react-over-nextjs.md
        ├── ADR-003-rest-over-graphql.md
        ├── ADR-004-compose-over-kubernetes.md
        └── ADR-005-python-over-golang.md
```

**Source file count:** backend 6 (`.py`) + frontend 7 (`.tsx`/`.ts`) = 13 — within full-stack limit of 12–15.

---

## Dependencies

### Backend (`pyproject.toml`)
```
fastapi>=0.111
uvicorn[standard]>=0.29
sqlalchemy[asyncio]>=2.0
asyncpg>=0.29
pydantic>=2.7
openai>=1.30
pytest>=8.0
httpx>=0.27
ruff>=0.4
mypy>=1.10
```

### Frontend (`package.json`)
```
react, react-dom  ^18
@tanstack/react-query  ^5
typescript  ^5
vite  ^5
@vitejs/plugin-react  ^4
```

---

## How to Run

### With Docker Compose (recommended)
```bash
# copy and fill in OPENAI_API_KEY
cp .env.example .env

docker compose up --build
# API: http://localhost:8000
# Frontend: http://localhost:5173
```

### Backend only
```bash
cd backend
pip install -e ".[dev]"
# start postgres separately, set DATABASE_URL env var
uvicorn app.main:app --reload
```

### Frontend only
```bash
cd frontend
npm install
npm run dev
```

### Tests
```bash
cd backend
pytest tests/
```

### Lint & type-check
```bash
cd backend
ruff check .
mypy app/
```

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async DSN, e.g. `postgresql+asyncpg://user:pass@db/cliniq` |
| `OPENAI_API_KEY` | OpenAI API key for the digest pipeline |
| `OPENAI_MODEL` | Model to use, default `gpt-4o-mini` |
