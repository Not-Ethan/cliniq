"""Unit tests for Task 3: REST API endpoints and idempotent article ingestion."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# ---------------------------------------------------------------------------
# SQLite-compatible test models
# Injected into the router module via monkeypatch to replace PostgreSQL models.
# These use standard SQLAlchemy types that work with aiosqlite.
# ---------------------------------------------------------------------------


class _TestBase(DeclarativeBase):
    pass


class _TestArticle(_TestBase):
    __tablename__ = "articles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(native_uuid=False), primary_key=True, default=uuid.uuid4
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    url_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    digest: Mapped["_TestDigest | None"] = relationship(
        "_TestDigest", back_populates="article", uselist=False
    )


class _TestDigest(_TestBase):
    __tablename__ = "digests"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(native_uuid=False), primary_key=True, default=uuid.uuid4
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(native_uuid=False),
        ForeignKey("articles.id", ondelete="CASCADE"),
        nullable=False,
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    article: Mapped["_TestArticle"] = relationship(
        "_TestArticle", back_populates="digest"
    )


# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

ARTICLE_PAYLOAD = {
    "url": "https://pubmed.ncbi.nlm.nih.gov/99999",
    "title": "Test RCT",
    "raw_text": "This is a long enough article text. " * 10,
}

MOCK_DIGEST_RESULT = {
    "summary": "Sentence one. Sentence two. Sentence three.",
    "confidence": 0.82,
    "tags": ["cardiology", "RCT", "aspirin"],
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def engine():
    """Fresh in-memory SQLite engine with test tables created."""
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(_TestBase.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def db_factory(engine):
    """Async session factory backed by the in-memory SQLite engine."""
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def client(engine, db_factory, monkeypatch):
    """
    AsyncClient pointed at the FastAPI app with:
    - Article/Digest in the router replaced with SQLite-compatible test models
    - get_db dependency overridden with the test session factory
    """
    from httpx import AsyncClient, ASGITransport

    import app.routers.articles as articles_mod

    monkeypatch.setattr(articles_mod, "Article", _TestArticle)
    monkeypatch.setattr(articles_mod, "Digest", _TestDigest)

    from app.main import app as fastapi_app
    from app.database import get_db

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_factory() as session:
            yield session

    fastapi_app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app), base_url="http://testserver"
    ) as c:
        yield c

    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def mock_run_digest():
    """Patch run_digest in the router to return a fixed DigestResult."""
    from app.schemas import DigestResult

    mock = AsyncMock(return_value=DigestResult(**MOCK_DIGEST_RESULT))
    with patch("app.routers.articles.run_digest", new=mock):
        yield mock


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_endpoint_returns_ok(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# POST /articles
# ---------------------------------------------------------------------------


class TestIngestArticle:
    @pytest.mark.asyncio
    async def test_ingest_new_article_returns_201(self, client, mock_run_digest):
        response = await client.post("/articles", json=ARTICLE_PAYLOAD)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert "article_id" in data
        assert "summary" in data
        assert data["summary"] == MOCK_DIGEST_RESULT["summary"]
        assert data["confidence"] == MOCK_DIGEST_RESULT["confidence"]
        assert data["tags"] == MOCK_DIGEST_RESULT["tags"]
        assert "created_at" in data
        assert "article_url" in data
        assert "article_title" in data

    @pytest.mark.asyncio
    async def test_ingest_duplicate_article_returns_200(self, client, mock_run_digest):
        first = await client.post("/articles", json=ARTICLE_PAYLOAD)
        assert first.status_code == 201

        second = await client.post("/articles", json=ARTICLE_PAYLOAD)
        assert second.status_code == 200

    @pytest.mark.asyncio
    async def test_ingest_duplicate_returns_same_digest_id(self, client, mock_run_digest):
        first = await client.post("/articles", json=ARTICLE_PAYLOAD)
        second = await client.post("/articles", json=ARTICLE_PAYLOAD)

        assert first.json()["id"] == second.json()["id"]

    @pytest.mark.asyncio
    async def test_ingest_calls_run_digest_once_on_duplicate(
        self, client, mock_run_digest
    ):
        await client.post("/articles", json=ARTICLE_PAYLOAD)
        await client.post("/articles", json=ARTICLE_PAYLOAD)

        assert mock_run_digest.call_count == 1

    @pytest.mark.asyncio
    async def test_ingest_persists_article_and_digest(
        self, client, mock_run_digest, db_factory
    ):
        response = await client.post("/articles", json=ARTICLE_PAYLOAD)
        assert response.status_code == 201

        async with db_factory() as session:
            from sqlalchemy import select, func

            article_count = await session.scalar(
                select(func.count()).select_from(_TestArticle)
            )
            digest_count = await session.scalar(
                select(func.count()).select_from(_TestDigest)
            )

        assert article_count == 1
        assert digest_count == 1


# ---------------------------------------------------------------------------
# GET /digests
# ---------------------------------------------------------------------------


class TestListDigests:
    @pytest.mark.asyncio
    async def test_list_digests_returns_all(self, client, mock_run_digest):
        # Ingest two different articles
        await client.post("/articles", json=ARTICLE_PAYLOAD)
        payload2 = {**ARTICLE_PAYLOAD, "url": "https://pubmed.ncbi.nlm.nih.gov/88888"}
        await client.post("/articles", json=payload2)

        response = await client.get("/digests")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] == 2
        assert len(data["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_digests_filters_by_tag(self, client, db_factory):
        # Insert two digests: one with 'cardiology', one without
        cardiology_article_id = uuid.uuid4()
        cardiology_digest_id = uuid.uuid4()
        other_article_id = uuid.uuid4()
        other_digest_id = uuid.uuid4()
        now = datetime.utcnow()

        async with db_factory() as session:
            session.add(
                _TestArticle(
                    id=cardiology_article_id,
                    url="https://pubmed.ncbi.nlm.nih.gov/11111",
                    url_hash="hash1",
                    title="Cardiology Study",
                    raw_text="x" * 60,
                    created_at=now,
                )
            )
            session.add(
                _TestDigest(
                    id=cardiology_digest_id,
                    article_id=cardiology_article_id,
                    summary="Cardiology summary.",
                    confidence=0.9,
                    tags=["cardiology", "RCT"],
                    created_at=now,
                )
            )
            session.add(
                _TestArticle(
                    id=other_article_id,
                    url="https://pubmed.ncbi.nlm.nih.gov/22222",
                    url_hash="hash2",
                    title="Oncology Study",
                    raw_text="y" * 60,
                    created_at=now,
                )
            )
            session.add(
                _TestDigest(
                    id=other_digest_id,
                    article_id=other_article_id,
                    summary="Oncology summary.",
                    confidence=0.7,
                    tags=["oncology", "chemotherapy"],
                    created_at=now,
                )
            )
            await session.commit()

        response = await client.get("/digests?tag=cardiology")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert "cardiology" in data["items"][0]["tags"]

    @pytest.mark.asyncio
    async def test_list_digests_filters_by_date_range(self, client, db_factory):
        # Insert two digests: one in 2024, one in 2025
        article_id_2024 = uuid.uuid4()
        digest_id_2024 = uuid.uuid4()
        article_id_2025 = uuid.uuid4()
        digest_id_2025 = uuid.uuid4()

        dt_2024 = datetime(2024, 6, 15, 12, 0, 0)
        dt_2025 = datetime(2025, 6, 15, 12, 0, 0)

        async with db_factory() as session:
            session.add(
                _TestArticle(
                    id=article_id_2024,
                    url="https://pubmed.ncbi.nlm.nih.gov/33333",
                    url_hash="hash3",
                    title="2024 Study",
                    raw_text="z" * 60,
                    created_at=dt_2024,
                )
            )
            session.add(
                _TestDigest(
                    id=digest_id_2024,
                    article_id=article_id_2024,
                    summary="2024 summary.",
                    confidence=0.8,
                    tags=["cardiology"],
                    created_at=dt_2024,
                )
            )
            session.add(
                _TestArticle(
                    id=article_id_2025,
                    url="https://pubmed.ncbi.nlm.nih.gov/44444",
                    url_hash="hash4",
                    title="2025 Study",
                    raw_text="w" * 60,
                    created_at=dt_2025,
                )
            )
            session.add(
                _TestDigest(
                    id=digest_id_2025,
                    article_id=article_id_2025,
                    summary="2025 summary.",
                    confidence=0.75,
                    tags=["neurology"],
                    created_at=dt_2025,
                )
            )
            await session.commit()

        response = await client.get(
            "/digests?date_from=2024-01-01&date_to=2024-12-31"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["id"] == str(digest_id_2024)


# ---------------------------------------------------------------------------
# GET /digests/{id}
# ---------------------------------------------------------------------------


class TestGetDigest:
    @pytest.mark.asyncio
    async def test_get_digest_by_id_returns_digest(self, client, mock_run_digest):
        post_resp = await client.post("/articles", json=ARTICLE_PAYLOAD)
        assert post_resp.status_code == 201
        digest_id = post_resp.json()["id"]

        response = await client.get(f"/digests/{digest_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == digest_id
        assert data["summary"] == MOCK_DIGEST_RESULT["summary"]
        assert data["confidence"] == MOCK_DIGEST_RESULT["confidence"]
        assert data["tags"] == MOCK_DIGEST_RESULT["tags"]

    @pytest.mark.asyncio
    async def test_get_digest_by_id_returns_404(self, client):
        unknown_id = str(uuid.uuid4())
        response = await client.get(f"/digests/{unknown_id}")
        assert response.status_code == 404
