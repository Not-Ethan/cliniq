"""Integration tests for ClinIQ REST API endpoints.

Uses httpx.AsyncClient with ASGI transport to fire real HTTP requests against
the full FastAPI application, backed by an in-memory SQLite database.

Note: aiosqlite must be installed for these tests to run:
  pip install aiosqlite
"""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import JSON, event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# ---------------------------------------------------------------------------
# SQLite compat: patch ARRAY type compilation before importing models/app
# Digest.tags uses postgresql.ARRAY(String); we remap to JSON for SQLite tests
# ---------------------------------------------------------------------------
from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler  # type: ignore[attr-defined]


def _visit_ARRAY(self: object, type_: object, **kw: object) -> str:  # noqa: N802
    return "JSON"


SQLiteTypeCompiler.visit_ARRAY = _visit_ARRAY  # type: ignore[attr-defined]

# After patching the DDL compilation, also redirect the ORM column type so that
# SQLAlchemy uses JSON processor (list <-> JSON text) when binding/reading values.
from app.models import Base, Digest  # noqa: E402

Digest.__table__.c.tags.type = JSON()

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas import DigestResult  # noqa: E402

# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

VALID_ARTICLE_PAYLOAD = {
    "url": "https://pubmed.ncbi.nlm.nih.gov/99999",
    "title": "Aspirin RCT in Cardiology",
    "raw_text": "This randomised controlled trial evaluated aspirin. " * 5,
}

MOCK_LLM_RESULT_DICT = {
    "summary": (
        "Aspirin reduced cardiac events in this RCT. "
        "The effect was dose-dependent. "
        "No major bleeding was observed."
    ),
    "confidence": 0.88,
    "tags": ["cardiology", "RCT", "aspirin"],
}


def _make_mock_llm() -> AsyncMock:
    mock = AsyncMock()
    mock.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
    return mock


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture(scope="function")
async def test_engine() -> AsyncGenerator[object, None]:
    """In-memory SQLite async engine; tables created fresh for each test."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_db_session(test_engine: object) -> AsyncGenerator[AsyncSession, None]:
    """Async session bound to the test SQLite engine."""
    factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        test_engine,  # type: ignore[arg-type]
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with factory() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(test_engine: object) -> AsyncGenerator[AsyncClient, None]:
    """httpx AsyncClient with app's get_db dependency overridden to use test SQLite DB."""
    factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        test_engine,  # type: ignore[arg-type]
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# POST /articles
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ingest_article_returns_201(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        response = await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert "summary" in data
    assert "confidence" in data
    assert "tags" in data
    assert "article_url" in data
    assert data["confidence"] == MOCK_LLM_RESULT_DICT["confidence"]
    assert data["tags"] == MOCK_LLM_RESULT_DICT["tags"]


@pytest.mark.asyncio
async def test_ingest_duplicate_returns_200(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        r1 = await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)
        r2 = await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    assert r1.status_code == 201
    assert r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]


@pytest.mark.asyncio
async def test_ingest_duplicate_calls_llm_only_once(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)
        await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)
        assert mock_llm.call_count == 1


# ---------------------------------------------------------------------------
# GET /digests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_digests_empty_returns_empty_list(client: AsyncClient) -> None:
    response = await client.get("/digests")
    assert response.status_code == 200
    data = response.json()
    assert data == {"items": [], "total": 0}


@pytest.mark.asyncio
async def test_list_digests_returns_created_digest(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    response = await client.get("/digests")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["summary"] == MOCK_LLM_RESULT_DICT["summary"]
    assert item["tags"] == MOCK_LLM_RESULT_DICT["tags"]


@pytest.mark.asyncio
async def test_list_digests_filter_by_tag_matches(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    # Tag present in mock result → 1 result
    r1 = await client.get("/digests", params={"tag": "cardiology"})
    assert r1.status_code == 200
    assert r1.json()["total"] == 1

    # Tag not present → 0 results
    r2 = await client.get("/digests", params={"tag": "oncology"})
    assert r2.status_code == 200
    assert r2.json()["total"] == 0


@pytest.mark.asyncio
async def test_list_digests_filter_by_date_range(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    past = today - timedelta(days=365)

    # Surrounding date range → 1 result
    r1 = await client.get(
        "/digests",
        params={"date_from": yesterday.isoformat(), "date_to": tomorrow.isoformat()},
    )
    assert r1.status_code == 200
    assert r1.json()["total"] == 1

    # Past date range (before creation) → 0 results
    r2 = await client.get(
        "/digests",
        params={"date_from": past.isoformat(), "date_to": yesterday.isoformat()},
    )
    assert r2.status_code == 200
    assert r2.json()["total"] == 0


# ---------------------------------------------------------------------------
# GET /digests/{id}
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_digest_by_id(client: AsyncClient) -> None:
    with patch("app.routers.articles.run_digest", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = DigestResult(**MOCK_LLM_RESULT_DICT)
        post_r = await client.post("/articles", json=VALID_ARTICLE_PAYLOAD)

    digest_id = post_r.json()["id"]
    response = await client.get(f"/digests/{digest_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == digest_id
    assert data["summary"] == MOCK_LLM_RESULT_DICT["summary"]
    assert data["confidence"] == MOCK_LLM_RESULT_DICT["confidence"]


@pytest.mark.asyncio
async def test_get_digest_not_found(client: AsyncClient) -> None:
    response = await client.get(
        "/digests/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
