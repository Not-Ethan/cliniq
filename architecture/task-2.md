# Task 2: LLM Digest Pipeline + Pydantic Schemas

## System Overview

This task implements the core AI feature of ClinIQ: an OpenAI prompt chain that transforms raw article text into a structured clinical digest. `llm.py` calls the OpenAI API in JSON mode, and the response is validated by a `DigestResult` Pydantic model before being returned to the caller. `schemas.py` also defines all other Pydantic request/response models used by the REST API (task-3), so this task is a shared schema contract that task-3 imports read-only.

## Files to Implement

### backend/app/schemas.py

**Responsibilities:**
- Define `ArticleIn` — the request body for `POST /articles`
- Define `DigestResult` — the validated LLM output (summary, confidence, tags)
- Define `DigestOut` — the full API response for a single digest (includes article metadata)
- Define `DigestListOut` — paginated list response wrapper

**Public Interface:**
```python
from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime
import uuid

class ArticleIn(BaseModel):
    url: HttpUrl                              # article source URL (used for dedup hash)
    title: str | None = None
    raw_text: str = Field(..., min_length=50) # minimum viable article body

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
```

**Dependencies:**
- `pydantic>=2.7`

**Example Usage:**
```python
from app.schemas import ArticleIn, DigestResult, DigestOut

# Validate incoming request
payload = ArticleIn(**request_body)

# Validate LLM JSON response
result = DigestResult.model_validate_json(llm_json_string)

# Build API response from ORM object
response = DigestOut.model_validate(orm_digest_obj)
```

---

### backend/app/llm.py

**Responsibilities:**
- Build the system + user prompt for the OpenAI chat completion
- Call the async OpenAI client with `response_format={"type": "json_object"}`
- Parse and validate the JSON response into a `DigestResult`
- Raise `ValueError` with a descriptive message if the LLM returns invalid JSON or fails Pydantic validation

**Public Interface:**
```python
from openai import AsyncOpenAI
from app.schemas import DigestResult

client: AsyncOpenAI  # initialized from OPENAI_API_KEY env var
MODEL: str           # read from OPENAI_MODEL env var, default "gpt-4o-mini"

SYSTEM_PROMPT: str = """You are a clinical evidence summariser...
Return JSON with keys: summary (string), confidence (float 0-1), tags (array of 3-5 strings)."""

async def run_digest(raw_text: str) -> DigestResult:
    """
    Call the OpenAI API and return a validated DigestResult.

    Args:
        raw_text: The full article text to summarise.

    Returns:
        DigestResult with summary, confidence, and tags.

    Raises:
        ValueError: If LLM response cannot be parsed or fails validation.
        openai.OpenAIError: On API communication failure (propagated to caller).
    """
    ...
```

**Dependencies:**
- `app.schemas.DigestResult`
- `openai>=1.30` (async client)
- `OPENAI_API_KEY` env var
- `OPENAI_MODEL` env var (default `gpt-4o-mini`)

**Example Usage:**
```python
from app.llm import run_digest

result = await run_digest("Randomised controlled trial of aspirin...")
print(result.summary)      # "Aspirin reduced..."
print(result.confidence)   # 0.87
print(result.tags)         # ["cardiology", "RCT", "aspirin"]
```

## Dependency Contracts (Read-Only)

### From task-1: backend/app/models.py

```python
# No direct import needed in llm.py or schemas.py
# schemas.py is a standalone module
```

## Test Expectations

### Unit Tests

**schemas.py**
- [ ] `test_article_in_rejects_short_raw_text`: `ArticleIn(url="http://x.com", raw_text="short")` raises `ValidationError`
- [ ] `test_article_in_accepts_valid_input`: `ArticleIn(url="http://example.com/article", raw_text="A"*50)` succeeds, `url` is an `HttpUrl`
- [ ] `test_digest_result_rejects_confidence_out_of_range`: `DigestResult(summary="...", confidence=1.5, tags=["a","b","c"])` raises `ValidationError`
- [ ] `test_digest_result_rejects_too_few_tags`: `DigestResult(summary="...", confidence=0.8, tags=["a","b"])` raises `ValidationError`
- [ ] `test_digest_result_rejects_too_many_tags`: Providing 6 tags raises `ValidationError`
- [ ] `test_digest_result_accepts_valid_data`: All fields in range, 3–5 tags → succeeds
- [ ] `test_digest_out_from_attributes`: `DigestOut.model_validate(orm_obj)` with a mock ORM object returns correct field values

**llm.py**
- [ ] `test_run_digest_returns_digest_result`: Mock `AsyncOpenAI.chat.completions.create` to return valid JSON; assert result is `DigestResult` with correct fields
- [ ] `test_run_digest_raises_on_invalid_json`: Mock API to return `{"bad_key": "value"}`; assert `ValueError` is raised
- [ ] `test_run_digest_raises_on_malformed_json`: Mock API to return non-JSON string; assert `ValueError` is raised
- [ ] `test_run_digest_uses_json_mode`: Verify the API call includes `response_format={"type": "json_object"}`
- [ ] `test_run_digest_propagates_openai_error`: Mock client to raise `openai.APIError`; assert it propagates without wrapping

### Test Data Requirements

```python
VALID_LLM_RESPONSE = json.dumps({
    "summary": "This RCT showed aspirin reduced cardiac events. The effect was dose-dependent. No major adverse events were observed.",
    "confidence": 0.87,
    "tags": ["cardiology", "RCT", "aspirin", "prevention"]
})

MOCK_ARTICLE_TEXT = "A" * 200  # minimal valid article text

MOCK_DIGEST_ORM = SimpleNamespace(
    id=uuid.uuid4(),
    article_id=uuid.uuid4(),
    summary="Test summary sentence one. Sentence two. Sentence three.",
    confidence=0.75,
    tags=["oncology", "chemotherapy"],
    created_at=datetime(2024, 1, 15, 12, 0, 0),
    article=SimpleNamespace(url="http://pubmed.test/123", title="Test Article")
)
```

### Mocking Requirements

- `openai.AsyncOpenAI` must be mocked via `unittest.mock.AsyncMock`
- Mock `client.chat.completions.create` to return an object with `.choices[0].message.content = VALID_LLM_RESPONSE`
- Do NOT call the real OpenAI API in any test
