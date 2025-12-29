# Task 1: Setup + Database Layer

## System Overview

This task establishes the foundational Python project configuration and the entire database layer that all other backend tasks depend on. It creates the SQLAlchemy async ORM models for `Article` and `Digest`, the async engine and session factory in `database.py`, and the project packaging/tooling config in `pyproject.toml` and `mypy.ini`. The Docker Compose file is seeded here with the PostgreSQL service so downstream tasks can assume a running database. Every other backend task imports from `app/models.py` and `app/database.py`, so the public interfaces defined here are read-only contracts for the rest of the project.

## Files to Implement

### backend/app/models.py

**Responsibilities:**
- Define the `Article` SQLAlchemy ORM model (url hash, raw text, metadata, created_at)
- Define the `Digest` SQLAlchemy ORM model (summary, confidence, tags, foreign key to article)
- Export the `Base` declarative base used for table creation

**Public Interface:**
```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Float, DateTime, ForeignKey, Text
from datetime import datetime
import uuid

class Base(DeclarativeBase):
    pass

class Article(Base):
    __tablename__ = "articles"

    id: Mapped[uuid.UUID]                    # primary key, server_default=uuid_generate_v4()
    url: Mapped[str]                         # original article URL
    url_hash: Mapped[str]                    # SHA-256 of url, unique index for dedup
    title: Mapped[str | None]
    raw_text: Mapped[str]                    # full article body
    created_at: Mapped[datetime]             # server_default=func.now()
    digest: Mapped["Digest | None"]          # back-populates="article"

class Digest(Base):
    __tablename__ = "digests"

    id: Mapped[uuid.UUID]                    # primary key
    article_id: Mapped[uuid.UUID]            # FK -> articles.id
    summary: Mapped[str]                     # 3-sentence LLM summary
    confidence: Mapped[float]                # 0.0–1.0
    tags: Mapped[list[str]]                  # stored as ARRAY or JSON
    created_at: Mapped[datetime]
    article: Mapped["Article"]               # back-populates="digest"
```

**Dependencies:**
- `sqlalchemy[asyncio]>=2.0`
- `asyncpg>=0.29`

**Example Usage:**
```python
from app.models import Base, Article, Digest
# used in database.py for table creation
async with engine.begin() as conn:
    await conn.run_sync(Base.metadata.create_all)
```

---

### backend/app/database.py

**Responsibilities:**
- Create the async SQLAlchemy engine from `DATABASE_URL` env var
- Expose an `AsyncSessionLocal` session factory
- Provide a `get_db` async generator for FastAPI dependency injection
- Expose `create_tables()` coroutine that runs `Base.metadata.create_all`

**Public Interface:**
```python
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine, create_async_engine, async_sessionmaker

DATABASE_URL: str  # read from os.environ["DATABASE_URL"]

engine: AsyncEngine
AsyncSessionLocal: async_sessionmaker[AsyncSession]

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yields a session, closes on exit."""
    ...

async def create_tables() -> None:
    """Create all tables defined in models.Base.metadata."""
    ...
```

**Dependencies:**
- `app.models.Base`
- `sqlalchemy[asyncio]>=2.0`
- `asyncpg>=0.29`

**Example Usage:**
```python
# In FastAPI lifespan
from app.database import create_tables, get_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield

# As a dependency
@router.get("/digests")
async def list_digests(db: AsyncSession = Depends(get_db)):
    ...
```

---

### backend/pyproject.toml

**Responsibilities:**
- Declare project name (`cliniq-backend`), version, and Python `>=3.12` requirement
- List all runtime dependencies (fastapi, uvicorn, sqlalchemy, asyncpg, pydantic, openai)
- List all dev/test dependencies (pytest, httpx, ruff, mypy, pytest-asyncio)
- Configure `[tool.ruff]` with line-length 88, select E/W/F/I rules
- Configure `[tool.mypy]` to point at `mypy.ini`

**Public Interface:**
```toml
[project]
name = "cliniq-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.111",
    "uvicorn[standard]>=0.29",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.29",
    "pydantic>=2.7",
    "openai>=1.30",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "httpx>=0.27",
    "pytest-asyncio>=0.23",
    "ruff>=0.4",
    "mypy>=1.10",
]

[tool.ruff]
line-length = 88
select = ["E", "W", "F", "I"]
```

---

### backend/mypy.ini

**Responsibilities:**
- Set `python_version = 3.12`
- Enable `strict = True`
- Ignore missing imports for third-party packages without stubs

**Public Interface:**
```ini
[mypy]
python_version = 3.12
strict = True
ignore_missing_imports = True
```

---

### docker-compose.yml

**Responsibilities:**
- Define a `db` PostgreSQL 16 service with health check
- Set `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` environment variables
- Expose port 5432 with a named volume for persistence
- Leave a stub `backend` service section (to be completed in task-4)

**Public Interface:**
```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: cliniq
      POSTGRES_PASSWORD: cliniq
      POSTGRES_DB: cliniq
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U cliniq"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

## Dependency Contracts (Read-Only)

None — this task has no upstream task dependencies.

## Test Expectations

### Unit Tests

- [ ] `test_article_model_has_required_columns`: Inspect `Article.__table__.columns`; assert columns `id`, `url`, `url_hash`, `raw_text`, `created_at` all present
- [ ] `test_digest_model_has_required_columns`: Inspect `Digest.__table__.columns`; assert columns `id`, `article_id`, `summary`, `confidence`, `tags`, `created_at` all present
- [ ] `test_url_hash_column_is_unique`: Assert `Article.__table__.c.url_hash.unique` is `True`
- [ ] `test_digest_has_foreign_key_to_article`: Assert `Digest.__table__.c.article_id` has a foreign key pointing to `articles.id`
- [ ] `test_get_db_yields_async_session`: Call `get_db()` generator; assert yielded object is an `AsyncSession` instance
- [ ] `test_create_tables_runs_without_error`: Mock `engine.begin()` and verify `run_sync(Base.metadata.create_all)` is called

### Test Data Requirements

- No database connection needed for model column inspection tests (inspect metadata directly)
- `get_db` test requires mocking `AsyncSessionLocal`

### Mocking Requirements

- Mock `create_async_engine` to avoid needing a real Postgres instance in unit tests
- Mock `AsyncSessionLocal` to return a fake async context manager in `test_get_db_yields_async_session`
