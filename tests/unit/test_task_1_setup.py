"""Unit tests for Task 1: project setup and database layer."""
from __future__ import annotations

import uuid
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


# ---------------------------------------------------------------------------
# Model column inspection tests (no DB connection required)
# ---------------------------------------------------------------------------


class TestArticleModel:
    def test_article_model_has_required_columns(self) -> None:
        from app.models import Article

        columns = {col.name for col in Article.__table__.columns}
        for required in ("id", "url", "url_hash", "raw_text", "created_at"):
            assert required in columns, f"Column '{required}' missing from Article"

    def test_url_hash_column_is_unique(self) -> None:
        from app.models import Article

        col = Article.__table__.c.url_hash
        assert col.unique is True, "url_hash column must have a unique constraint"


class TestDigestModel:
    def test_digest_model_has_required_columns(self) -> None:
        from app.models import Digest

        columns = {col.name for col in Digest.__table__.columns}
        for required in ("id", "article_id", "summary", "confidence", "tags", "created_at"):
            assert required in columns, f"Column '{required}' missing from Digest"

    def test_digest_has_foreign_key_to_article(self) -> None:
        from app.models import Digest

        col = Digest.__table__.c.article_id
        fk_targets = {fk.target_fullname for fk in col.foreign_keys}
        assert "articles.id" in fk_targets, (
            "article_id must have a FK pointing to articles.id"
        )


# ---------------------------------------------------------------------------
# database.py tests
# ---------------------------------------------------------------------------


class TestGetDb:
    @pytest.mark.asyncio
    async def test_get_db_yields_async_session(self) -> None:
        """get_db() must yield an AsyncSession instance."""
        fake_session = AsyncMock(spec=AsyncSession)

        # async context manager that yields the fake session
        fake_cm = AsyncMock()
        fake_cm.__aenter__ = AsyncMock(return_value=fake_session)
        fake_cm.__aexit__ = AsyncMock(return_value=False)

        with patch("app.database.AsyncSessionLocal", return_value=fake_cm):
            from app.database import get_db

            gen: AsyncGenerator[AsyncSession, None] = get_db()
            session = await gen.__anext__()
            assert isinstance(session, AsyncSession), (
                f"get_db must yield AsyncSession, got {type(session)}"
            )
            # close the generator
            try:
                await gen.aclose()
            except StopAsyncIteration:
                pass


class TestCreateTables:
    @pytest.mark.asyncio
    async def test_create_tables_runs_without_error(self) -> None:
        """create_tables() must call run_sync(Base.metadata.create_all)."""
        from app.models import Base

        mock_conn = AsyncMock()
        mock_conn.run_sync = AsyncMock()

        mock_begin_cm = AsyncMock()
        mock_begin_cm.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_begin_cm.__aexit__ = AsyncMock(return_value=False)

        mock_engine = MagicMock()
        mock_engine.begin = MagicMock(return_value=mock_begin_cm)

        with patch("app.database.engine", mock_engine):
            from app.database import create_tables

            await create_tables()

        mock_conn.run_sync.assert_called_once_with(Base.metadata.create_all)
