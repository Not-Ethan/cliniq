# Task 3: REST API + Idempotent Ingestion

## System Overview

This task wires together the FastAPI application, registering the three REST endpoints that form ClinIQ's public API. The `POST /articles` endpoint performs SHA-256 deduplication on the article URL before invoking the LLM pipeline, returning `200` with the existing digest on a duplicate and `201` on a new ingest. `GET /digests` supports filtering by specialty tag and date range. `GET /digests/{id}` returns a single digest. The `main.py` module handles lifespan events (table creation on startup) and registers the router.

## Files to Implement

### backend/app/routers/articles.py

**Responsibilities:**
- Implement `POST /articles`: hash URL, check for existing digest, call `run_digest`, persist `Article` + `Digest`, return `DigestOut`
- Implement `GET /digests`: query all digests with optional `tag` and `date_from`/`date_to` filters; return `DigestListOut`
- Implement `GET /digests/{id}`: fetch single digest by UUID; return `DigestOut` or 404
- Use `Depends(get_db)` for all database access
- Hash article URL with `hashlib.sha256(url.encode()).hexdigest()`

**Public Interface:**
```python
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas import ArticleIn, DigestOut, DigestListOut
from app.database import get_db
import uuid
from datetime import date

router = APIRouter()

@router.post("/articles", response_model=DigestOut, status_code=status.HTTP_201_CREATED)
async def ingest_article(
    payload: ArticleIn,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> DigestOut:
    """
    Ingest article and run LLM digest pipeline.
    Returns 201 on new ingest, 200 with existing digest on duplicate URL.
    """
    ...

@router.get("/digests", response_model=DigestListOut)
async def list_digests(
    tag: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: AsyncSession = Depends(get_db),
) -> DigestListOut:
    """List all digests with optional tag and date filters."""
    ...

@router.get("/digests/{digest_id}", response_model=DigestOut)
async def get_digest(
    digest_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> DigestOut:
    """Fetch a single digest by ID. Returns 404 if not found."""
    ...
```

**Dependencies:**
- `app.schemas.ArticleIn`, `DigestOut`, `DigestListOut`
- `app.database.get_db`
- `app.models.Article`, `app.models.Digest`
- `app.llm.run_digest`
- `hashlib` (stdlib)

**Example Usage:**
```python
# POST /articles — new article
POST /articles
{
  "url": "https://pubmed.ncbi.nlm.nih.gov/12345",
  "title": "Aspirin RCT",
  "raw_text": "This randomised controlled trial..."
}
# → HTTP 201, DigestOut JSON

# POST /articles — duplicate
# Same URL again → HTTP 200, same DigestOut JSON

# GET /digests?tag=cardiology&date_from=2024-01-01
# → HTTP 200, DigestListOut JSON

# GET /digests/3fa85f64-5717-4562-b3fc-2c963f66afa6
# → HTTP 200, DigestOut JSON  (or 404)
```

---

### backend/app/main.py

**Responsibilities:**
- Create the FastAPI app with title, version, and description
- Implement an `asynccontextmanager` lifespan that calls `create_tables()` on startup
- Include `articles.router` with prefix `""` (routes are already prefixed in the router)
- Expose a `GET /health` endpoint returning `{"status": "ok"}`

**Public Interface:**
```python
from fastapi import FastAPI
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.database import create_tables
    await create_tables()
    yield

app = FastAPI(
    title="ClinIQ",
    version="0.1.0",
    description="Clinical digest engine powered by LLM",
    lifespan=lifespan,
)

# router registered:
# app.include_router(articles_router)

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
```

**Dependencies:**
- `app.routers.articles.router`
- `app.database.create_tables`

## Dependency Contracts (Read-Only)

### From task-1: backend/app/models.py

```python
class Article(Base):
    id: Mapped[uuid.UUID]
    url: Mapped[str]
    url_hash: Mapped[str]     # unique — used for dedup lookup
    title: Mapped[str | None]
    raw_text: Mapped[str]
    created_at: Mapped[datetime]

class Digest(Base):
    id: Mapped[uuid.UUID]
    article_id: Mapped[uuid.UUID]
    summary: Mapped[str]
    confidence: Mapped[float]
    tags: Mapped[list[str]]
    created_at: Mapped[datetime]
```

### From task-1: backend/app/database.py

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]: ...
async def create_tables() -> None: ...
```

### From task-2: backend/app/schemas.py

```python
class ArticleIn(BaseModel):
    url: HttpUrl
    title: str | None
    raw_text: str

class DigestResult(BaseModel):
    summary: str
    confidence: float
    tags: list[str]

class DigestOut(BaseModel):
    id: uuid.UUID
    article_id: uuid.UUID
    summary: str
    confidence: float
    tags: list[str]
    created_at: datetime
    article_url: str
    article_title: str | None

class DigestListOut(BaseModel):
    items: list[DigestOut]
    total: int
```

### From task-2: backend/app/llm.py

```python
async def run_digest(raw_text: str) -> DigestResult: ...
```

## Test Expectations

### Unit Tests

- [ ] `test_health_endpoint_returns_ok`: `GET /health` returns `200` with `{"status": "ok"}`
- [ ] `test_ingest_new_article_returns_201`: Post a valid `ArticleIn`; mock `run_digest` to return a valid `DigestResult`; assert HTTP 201 and `DigestOut` shape in response
- [ ] `test_ingest_duplicate_article_returns_200`: Post the same URL twice; second call returns HTTP 200 (not 201) with the same digest id
- [ ] `test_ingest_calls_run_digest_once_on_duplicate`: After two identical POSTs, `run_digest` is called exactly once
- [ ] `test_ingest_persists_article_and_digest`: After a successful POST, the database contains one `Article` and one `Digest`
- [ ] `test_list_digests_returns_all`: `GET /digests` returns all digests in `DigestListOut` format with correct `total`
- [ ] `test_list_digests_filters_by_tag`: `GET /digests?tag=cardiology` returns only digests whose `tags` contain `"cardiology"`
- [ ] `test_list_digests_filters_by_date_range`: `GET /digests?date_from=2024-01-01&date_to=2024-12-31` returns only digests within that range
- [ ] `test_get_digest_by_id_returns_digest`: `GET /digests/{id}` with a valid UUID returns `DigestOut`
- [ ] `test_get_digest_by_id_returns_404`: `GET /digests/{unknown_uuid}` returns HTTP 404

### Test Data Requirements

```python
ARTICLE_PAYLOAD = {
    "url": "https://pubmed.ncbi.nlm.nih.gov/99999",
    "title": "Test RCT",
    "raw_text": "This is a long enough article text. " * 10
}

MOCK_DIGEST_RESULT = {
    "summary": "Sentence one. Sentence two. Sentence three.",
    "confidence": 0.82,
    "tags": ["cardiology", "RCT", "aspirin"]
}
```

### Mocking Requirements

- `app.llm.run_digest` must be mocked in all API tests to avoid real OpenAI calls
- Database should use an **in-memory SQLite async engine** for test isolation (not mocked — real queries must execute)
- Override FastAPI's `get_db` dependency in tests with a test session factory
- Test database should be created fresh for each test (use pytest fixtures with `scope="function"`)
