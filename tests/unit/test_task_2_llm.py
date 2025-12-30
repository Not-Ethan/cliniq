"""Unit tests for LLM digest pipeline and Pydantic schemas (task-2)."""

import json
import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

VALID_LLM_RESPONSE = json.dumps(
    {
        "summary": (
            "This RCT showed aspirin reduced cardiac events. "
            "The effect was dose-dependent. "
            "No major adverse events were observed."
        ),
        "confidence": 0.87,
        "tags": ["cardiology", "RCT", "aspirin", "prevention"],
    }
)

MOCK_ARTICLE_TEXT = "A" * 200

MOCK_DIGEST_ORM = SimpleNamespace(
    id=uuid.uuid4(),
    article_id=uuid.uuid4(),
    summary="Test summary sentence one. Sentence two. Sentence three.",
    confidence=0.75,
    tags=["oncology", "chemotherapy"],
    created_at=datetime(2024, 1, 15, 12, 0, 0),
    article=SimpleNamespace(url="http://pubmed.test/123", title="Test Article"),
    article_url="http://pubmed.test/123",
    article_title="Test Article",
)


# ---------------------------------------------------------------------------
# schemas.py — ArticleIn
# ---------------------------------------------------------------------------


class TestArticleIn:
    def test_article_in_rejects_short_raw_text(self):
        from app.schemas import ArticleIn

        with pytest.raises(ValidationError):
            ArticleIn(url="http://x.com", raw_text="short")

    def test_article_in_accepts_valid_input(self):
        from app.schemas import ArticleIn, HttpUrl

        article = ArticleIn(url="http://example.com/article", raw_text="A" * 50)
        assert article is not None
        assert isinstance(article.url, HttpUrl)

    def test_article_in_url_is_http_url(self):
        from app.schemas import ArticleIn, HttpUrl

        article = ArticleIn(url="http://example.com/article", raw_text="B" * 50)
        assert isinstance(article.url, HttpUrl)

    def test_article_in_title_optional(self):
        from app.schemas import ArticleIn

        article = ArticleIn(url="http://example.com/", raw_text="C" * 50)
        assert article.title is None

        article_with_title = ArticleIn(
            url="http://example.com/", raw_text="C" * 50, title="My Article"
        )
        assert article_with_title.title == "My Article"


# ---------------------------------------------------------------------------
# schemas.py — DigestResult
# ---------------------------------------------------------------------------


class TestDigestResult:
    def test_digest_result_rejects_confidence_out_of_range(self):
        from app.schemas import DigestResult

        with pytest.raises(ValidationError):
            DigestResult(
                summary="Summary sentence one. Two. Three.",
                confidence=1.5,
                tags=["a", "b", "c"],
            )

    def test_digest_result_rejects_negative_confidence(self):
        from app.schemas import DigestResult

        with pytest.raises(ValidationError):
            DigestResult(
                summary="Summary sentence one. Two. Three.",
                confidence=-0.1,
                tags=["a", "b", "c"],
            )

    def test_digest_result_rejects_too_few_tags(self):
        from app.schemas import DigestResult

        with pytest.raises(ValidationError):
            DigestResult(
                summary="Summary sentence one. Two. Three.",
                confidence=0.8,
                tags=["a", "b"],
            )

    def test_digest_result_rejects_too_many_tags(self):
        from app.schemas import DigestResult

        with pytest.raises(ValidationError):
            DigestResult(
                summary="Summary sentence one. Two. Three.",
                confidence=0.8,
                tags=["a", "b", "c", "d", "e", "f"],
            )

    def test_digest_result_accepts_valid_data(self):
        from app.schemas import DigestResult

        result = DigestResult(
            summary="Summary sentence one. Two. Three.",
            confidence=0.9,
            tags=["cardiology", "RCT", "aspirin"],
        )
        assert result.summary == "Summary sentence one. Two. Three."
        assert result.confidence == 0.9
        assert result.tags == ["cardiology", "RCT", "aspirin"]

    def test_digest_result_accepts_five_tags(self):
        from app.schemas import DigestResult

        result = DigestResult(
            summary="Summary sentence one. Two. Three.",
            confidence=0.5,
            tags=["a", "b", "c", "d", "e"],
        )
        assert len(result.tags) == 5

    def test_digest_result_from_json(self):
        from app.schemas import DigestResult

        result = DigestResult.model_validate_json(VALID_LLM_RESPONSE)
        assert result.confidence == 0.87
        assert len(result.tags) == 4


# ---------------------------------------------------------------------------
# schemas.py — DigestOut
# ---------------------------------------------------------------------------


class TestDigestOut:
    def test_digest_out_from_attributes(self):
        from app.schemas import DigestOut

        orm_obj = MOCK_DIGEST_ORM
        digest = DigestOut.model_validate(orm_obj)

        assert digest.id == orm_obj.id
        assert digest.article_id == orm_obj.article_id
        assert digest.summary == orm_obj.summary
        assert digest.confidence == orm_obj.confidence
        assert digest.tags == orm_obj.tags
        assert digest.created_at == orm_obj.created_at
        assert digest.article_url == orm_obj.article_url
        assert digest.article_title == orm_obj.article_title

    def test_digest_out_fields_present(self):
        from app.schemas import DigestOut

        digest = DigestOut.model_validate(MOCK_DIGEST_ORM)
        assert digest.article_url == "http://pubmed.test/123"
        assert digest.article_title == "Test Article"


# ---------------------------------------------------------------------------
# llm.py — run_digest
# ---------------------------------------------------------------------------


def _make_mock_openai_response(content: str) -> MagicMock:
    """Build a mock object that mimics openai ChatCompletion response."""
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
class TestRunDigest:
    async def test_run_digest_returns_digest_result(self):
        from app.schemas import DigestResult

        mock_response = _make_mock_openai_response(VALID_LLM_RESPONSE)
        mock_create = AsyncMock(return_value=mock_response)

        with patch("app.llm.client") as mock_client:
            mock_client.chat.completions.create = mock_create

            from app.llm import run_digest

            result = await run_digest(MOCK_ARTICLE_TEXT)

        assert isinstance(result, DigestResult)
        assert result.confidence == 0.87
        assert result.tags == ["cardiology", "RCT", "aspirin", "prevention"]

    async def test_run_digest_raises_on_invalid_json(self):
        bad_response = json.dumps({"bad_key": "value"})
        mock_response = _make_mock_openai_response(bad_response)
        mock_create = AsyncMock(return_value=mock_response)

        with patch("app.llm.client") as mock_client:
            mock_client.chat.completions.create = mock_create

            from app.llm import run_digest

            with pytest.raises(ValueError):
                await run_digest(MOCK_ARTICLE_TEXT)

    async def test_run_digest_raises_on_malformed_json(self):
        mock_response = _make_mock_openai_response("not valid json at all }{")
        mock_create = AsyncMock(return_value=mock_response)

        with patch("app.llm.client") as mock_client:
            mock_client.chat.completions.create = mock_create

            from app.llm import run_digest

            with pytest.raises(ValueError):
                await run_digest(MOCK_ARTICLE_TEXT)

    async def test_run_digest_uses_json_mode(self):
        mock_response = _make_mock_openai_response(VALID_LLM_RESPONSE)
        mock_create = AsyncMock(return_value=mock_response)

        with patch("app.llm.client") as mock_client:
            mock_client.chat.completions.create = mock_create

            from app.llm import run_digest

            await run_digest(MOCK_ARTICLE_TEXT)

        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs.get("response_format") == {"type": "json_object"}

    async def test_run_digest_propagates_openai_error(self):
        import openai

        mock_create = AsyncMock(
            side_effect=openai.APIError("API failure", request=MagicMock(), body=None)
        )

        with patch("app.llm.client") as mock_client:
            mock_client.chat.completions.create = mock_create

            from app.llm import run_digest

            with pytest.raises(openai.APIError):
                await run_digest(MOCK_ARTICLE_TEXT)
