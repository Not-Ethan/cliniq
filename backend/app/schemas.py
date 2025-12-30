from datetime import datetime
import uuid

from pydantic import BaseModel, Field, HttpUrl


class ArticleIn(BaseModel):
    url: HttpUrl
    title: str | None = None
    raw_text: str = Field(..., min_length=50)


class DigestResult(BaseModel):
    """Validated LLM output — never returned to callers with invalid fields."""

    summary: str = Field(..., description="3-sentence clinical summary")
    confidence: float = Field(..., ge=0.0, le=1.0)
    tags: list[str] = Field(..., min_length=3, max_length=5)


class DigestOut(BaseModel):
    id: uuid.UUID
    article_id: uuid.UUID
    summary: str
    confidence: float
    tags: list[str]
    created_at: datetime
    article_url: str
    article_title: str | None

    model_config = {"from_attributes": True}


class DigestListOut(BaseModel):
    items: list[DigestOut]
    total: int
