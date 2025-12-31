"""ClinIQ FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.routers import articles


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    from app.database import create_tables

    await create_tables()
    yield


app = FastAPI(
    title="ClinIQ",
    version="0.1.0",
    description="Clinical digest engine powered by LLM",
    lifespan=lifespan,
)

app.include_router(articles.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
