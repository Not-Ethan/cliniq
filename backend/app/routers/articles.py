"""REST API endpoints for ClinIQ article ingestion and digest retrieval."""
from __future__ import annotations

import hashlib
import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import cast, select, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.llm import run_digest
from app.models import Article, Digest
from app.schemas import ArticleIn, DigestListOut, DigestOut

router = APIRouter()


def _to_digest_out(digest: Digest, article: Article) -> DigestOut:
    return DigestOut(
        id=digest.id,
        article_id=digest.article_id,
        summary=digest.summary,
        confidence=digest.confidence,
        tags=digest.tags,
        created_at=digest.created_at,
        article_url=article.url,
        article_title=article.title,
    )


@router.post("/articles", response_model=DigestOut, status_code=status.HTTP_201_CREATED)
async def ingest_article(
    payload: ArticleIn,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> DigestOut:
    """Ingest article and run LLM digest pipeline.

    Returns 201 on new ingest, 200 with existing digest on duplicate URL.
    """
    url_str = str(payload.url)
    url_hash = hashlib.sha256(url_str.encode()).hexdigest()

    # Check for existing article (idempotency by URL hash)
    result = await db.execute(select(Article).where(Article.url_hash == url_hash))
    existing_article = result.scalar_one_or_none()

    if existing_article is not None:
        digest_result = await db.execute(
            select(Digest).where(Digest.article_id == existing_article.id)
        )
        existing_digest = digest_result.scalar_one()
        response.status_code = status.HTTP_200_OK
        return _to_digest_out(existing_digest, existing_article)

    # New article: run LLM pipeline
    llm_result = await run_digest(payload.raw_text)

    article = Article(
        url=url_str,
        url_hash=url_hash,
        title=payload.title,
        raw_text=payload.raw_text,
    )
    db.add(article)
    await db.flush()  # Populate generated ID before creating Digest

    digest = Digest(
        article_id=article.id,
        summary=llm_result.summary,
        confidence=llm_result.confidence,
        tags=llm_result.tags,
    )
    db.add(digest)
    await db.commit()
    await db.refresh(digest)

    return _to_digest_out(digest, article)


@router.get("/digests", response_model=DigestListOut)
async def list_digests(
    tag: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: AsyncSession = Depends(get_db),
) -> DigestListOut:
    """List all digests with optional tag and date filters."""
    stmt = select(Digest, Article).join(Article, Digest.article_id == Article.id)

    if tag is not None:
        col_type = Digest.__table__.c.tags.type
        if hasattr(col_type, "item_type"):
            # PostgreSQL ARRAY type — use native array contains operator
            stmt = stmt.where(Digest.tags.contains([tag]))
        else:
            # SQLite JSON/TEXT fallback — search JSON array string representation
            stmt = stmt.where(cast(Digest.tags, String).like(f'%"{tag}"%'))

    if date_from is not None:
        stmt = stmt.where(
            Digest.created_at >= datetime.combine(date_from, datetime.min.time())
        )

    if date_to is not None:
        stmt = stmt.where(
            Digest.created_at <= datetime.combine(date_to, datetime.max.time())
        )

    result = await db.execute(stmt)
    rows = result.all()

    items = [_to_digest_out(d, a) for d, a in rows]
    return DigestListOut(items=items, total=len(items))


@router.get("/digests/{digest_id}", response_model=DigestOut)
async def get_digest(
    digest_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> DigestOut:
    """Fetch a single digest by ID. Returns 404 if not found."""
    result = await db.execute(
        select(Digest, Article)
        .join(Article, Digest.article_id == Article.id)
        .where(Digest.id == digest_id)
    )
    row = result.one_or_none()

    if row is None:
        raise HTTPException(status_code=404, detail="Digest not found")

    digest, article = row
    return _to_digest_out(digest, article)
