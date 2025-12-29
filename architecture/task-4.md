# Task 4: Integration Tests + CI Pipeline + Docker

## System Overview

This task adds the pytest + httpx integration test suite that exercises all three API endpoints against a real in-memory SQLite database, wires up the GitHub Actions CI workflow (lint → type-check → test → Docker image build), and provides the backend `Dockerfile`. The `docker-compose.yml` is updated to add the backend service pointing to the Dockerfile. Tests in this task are integration-level — they boot the full FastAPI application and fire real HTTP requests through the ASGI transport layer.

## Files to Implement

### backend/tests/test_api.py

**Responsibilities:**
- Boot the full FastAPI app via `httpx.AsyncClient(app=app, base_url="http://test")`
- Override `get_db` dependency with a test SQLite session factory
- Test all three endpoints: `POST /articles`, `GET /digests`, `GET /digests/{id}`
- Test idempotency: same URL twice returns `200` on second call, `run_digest` called once
- Test filter queries: `tag=`, `date_from=`, `date_to=`
- Test error cases: `GET /digests/{unknown_id}` returns 404

**Public Interface:**
```python
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch
from app.main import app
from app.database import get_db

# pytest.ini / pyproject.toml must set:
# asyncio_mode = "auto"

@pytest_asyncio.fixture
async def client(test_db_session) -> AsyncClient:
    """Returns a test httpx client with db dependency overridden."""
    ...

@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_ingest_article_returns_201(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_ingest_duplicate_returns_200(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_list_digests(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_list_digests_tag_filter(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_get_digest_by_id(client: AsyncClient) -> None: ...

@pytest.mark.asyncio
async def test_get_digest_not_found(client: AsyncClient) -> None: ...
```

**Dependencies:**
- `app.main.app`
- `app.database.get_db`, `AsyncSessionLocal`
- `app.schemas.DigestOut`, `DigestListOut`
- `pytest>=8.0`, `pytest-asyncio>=0.23`, `httpx>=0.27`

**Example Usage:**
```python
# Inside test — mock run_digest, fire real HTTP request
with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
    mock_llm.return_value = DigestResult(
        summary="S1. S2. S3.", confidence=0.9, tags=["cardiology", "RCT", "aspirin"]
    )
    response = await client.post("/articles", json=ARTICLE_PAYLOAD)
    assert response.status_code == 201
    data = response.json()
    assert data["confidence"] == 0.9
```

---

### backend/Dockerfile

**Responsibilities:**
- Use `python:3.12-slim` as base image
- Install dependencies via `pip install -e ".[dev]"` from copied `pyproject.toml`
- Copy application source into `/app/backend`
- Set `WORKDIR /app/backend`
- Expose port 8000
- Default `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`
- Multi-stage is NOT required; keep it simple and cross-platform

**Public Interface:**
```dockerfile
FROM python:3.12-slim

WORKDIR /app/backend

COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[dev]"

COPY app/ app/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### .github/workflows/ci.yml

**Responsibilities:**
- Trigger on `push` and `pull_request` to any branch
- Job 1 `test`: checkout → setup Python 3.12 → install deps → run `ruff check .` → run `mypy app/` → run `pytest tests/ -v`
- Job 2 `docker`: checkout → `docker build -t cliniq-backend ./backend` → smoke-test with `docker run --rm cliniq-backend python -c "from app.main import app"`
- Use `ubuntu-latest` runner for cross-platform compatibility
- Job 2 depends on Job 1 (`needs: test`)

**Public Interface:**
```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e ".[dev]"
      - run: ruff check .
      - run: mypy app/
      - run: pytest tests/ -v

  docker:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t cliniq-backend ./backend
      - run: docker run --rm cliniq-backend python -c "from app.main import app; print('OK')"
```

---

### docker-compose.yml (updated)

**Responsibilities:**
- Add the `backend` service using `build: ./backend`
- Set `DATABASE_URL` and `OPENAI_API_KEY` env vars (read from `.env` file)
- Make backend `depends_on: db` with condition `service_healthy`
- Map port `8000:8000`

**Public Interface:**
```yaml
services:
  db:
    # (unchanged from task-1)

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://cliniq:cliniq@db/cliniq
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4o-mini}
    depends_on:
      db:
        condition: service_healthy
    env_file:
      - .env
```

## Dependency Contracts (Read-Only)

### From task-1: backend/app/database.py

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]: ...
async def create_tables() -> None: ...
```

### From task-2: backend/app/schemas.py

```python
class DigestResult(BaseModel):
    summary: str
    confidence: float
    tags: list[str]
```

### From task-3: backend/app/main.py

```python
app: FastAPI  # the application instance, importable for test client
```

### From task-3: backend/app/routers/articles.py

```python
# The router is registered on app; tests call HTTP endpoints directly.
# run_digest is imported at app.routers.articles.run_digest — patch at that path.
```

## Test Expectations

### Integration Tests

- [ ] `test_health_returns_ok`: `GET /health` → 200, body `{"status": "ok"}`
- [ ] `test_ingest_new_article_returns_201_with_digest_fields`: POST valid payload → 201, response has `id`, `summary`, `confidence`, `tags`, `article_url`
- [ ] `test_ingest_duplicate_url_returns_200_same_id`: POST same URL twice → second response is 200 with identical `id` as first
- [ ] `test_ingest_duplicate_calls_llm_only_once`: After two identical POSTs, mock LLM call count is exactly 1
- [ ] `test_list_digests_empty_returns_empty_list`: Fresh DB → `GET /digests` → `{"items": [], "total": 0}`
- [ ] `test_list_digests_returns_created_digest`: After ingest → `GET /digests` → items has 1 entry matching posted data
- [ ] `test_list_digests_filter_by_tag_matches`: Ingest with tags `["cardiology"]`; `GET /digests?tag=cardiology` → 1 result; `GET /digests?tag=oncology` → 0 results
- [ ] `test_list_digests_filter_by_date_range`: Ingest creates a digest; filter with surrounding date range → 1 result; filter with past date range → 0 results
- [ ] `test_get_digest_by_valid_id`: After ingest, `GET /digests/{id}` → 200, full `DigestOut`
- [ ] `test_get_digest_unknown_id_returns_404`: `GET /digests/00000000-0000-0000-0000-000000000000` → 404

### Test Data Requirements

```python
VALID_ARTICLE_PAYLOAD = {
    "url": "https://pubmed.ncbi.nlm.nih.gov/99999",
    "title": "Aspirin RCT in Cardiology",
    "raw_text": "This randomised controlled trial evaluated aspirin. " * 5
}

MOCK_LLM_RESULT_DICT = {
    "summary": "Aspirin reduced cardiac events in this RCT. The effect was dose-dependent. No major bleeding was observed.",
    "confidence": 0.88,
    "tags": ["cardiology", "RCT", "aspirin"]
}
```

### Mocking Requirements

- Patch `app.routers.articles.run_digest` (NOT `app.llm.run_digest`) in all tests that trigger `POST /articles`
- Database: use `aiosqlite` + in-memory SQLite via `create_async_engine("sqlite+aiosqlite:///:memory:")`
- Override `app.dependency_overrides[get_db]` with a fixture that yields a test session
- Call `Base.metadata.create_all` on the test engine in a session-scoped fixture
- Never let the real OpenAI API be called in any test
