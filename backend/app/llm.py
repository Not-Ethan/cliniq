import json
import os

from openai import AsyncOpenAI

from app.schemas import DigestResult

client: AsyncOpenAI = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
MODEL: str = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT: str = (
    "You are a clinical evidence summariser. "
    "Given the full text of a medical article, produce a structured JSON response. "
    "Return JSON with keys: summary (string, exactly 3 sentences summarising the clinical "
    "findings), confidence (float 0-1 reflecting how well-supported the findings are), "
    "tags (array of 3-5 lowercase specialty/topic strings)."
)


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
    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": raw_text},
        ],
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content

    try:
        data = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"LLM returned non-JSON response: {content!r}") from exc

    try:
        return DigestResult.model_validate(data)
    except Exception as exc:
        raise ValueError(f"LLM response failed schema validation: {exc}") from exc
