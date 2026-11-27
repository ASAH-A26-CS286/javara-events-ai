import asyncio
from collections.abc import Awaitable
from functools import lru_cache
from typing import Literal

import httpx
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from app.core.config import get_settings

# Gemini API limit: maximum 100 texts per embed_content request.
_EMBED_BATCH_SIZE = 100

EmbedTaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


class ProviderError(Exception):
    """Gemini error (timeout/5xx/4xx/empty response); caller decide fallback."""


@lru_cache
def get_client() -> genai.Client:
    settings = get_settings()
    return genai.Client(
        api_key=settings.gemini_api_key.get_secret_value(),
        http_options=types.HttpOptions(
            timeout=int(settings.upstream_timeout_seconds * 1000),
            retry_options=types.HttpRetryOptions(
                attempts=2, initial_delay=0.5, max_delay=2
            ),
        ),
    )


async def _call[T](op: str, call: Awaitable[T], timeout: float | None = None) -> T:
    """Runs one Gemini call with an overall timeout and wraps SDK errors in ProviderError.

    timeout caps the whole call including SDK retries; None = the default
    budget derived from upstream_timeout_seconds.
    """
    settings = get_settings()
    if timeout is None:
        timeout = settings.upstream_timeout_seconds * 2 + 3
    try:
        async with asyncio.timeout(timeout):
            return await call
    except (TimeoutError, httpx.TimeoutException) as e:
        raise ProviderError(f"gemini {op} timeout") from e
    except errors.APIError as e:
        raise ProviderError(f"gemini {op} error {e.code}") from e


async def generate_text(
    prompt: str,
    *,
    response_schema: type[BaseModel] | None = None,
    timeout: float | None = None,
) -> str:
    """Generates text. With response_schema, Gemini returns JSON matching that model."""
    settings = get_settings()
    config = (
        types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
        )
        if response_schema
        else None
    )
    response = await _call(
        "text",
        get_client().aio.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        ),
        timeout=timeout,
    )
    return response.text or ""


async def generate_image(
    prompt: str,
    *,
    model: str | None = None,
    aspect_ratio: str | None = None,
    timeout: float | None = None,
) -> bytes:
    """Generates one image and returns its raw bytes (PNG/JPEG, per the model's output).

    model: None = gemini_image_model; the caller passes gemini_image_fallback_model
    for the backup step. aspect_ratio e.g. "4:5" or "9:16"; None = model default.
    timeout: see _call.
    """
    settings = get_settings()
    config = types.GenerateContentConfig(
        response_modalities=["IMAGE"],
        image_config=types.ImageConfig(aspect_ratio=aspect_ratio)
        if aspect_ratio
        else None,
    )
    response = await _call(
        "image",
        get_client().aio.models.generate_content(
            model=model or settings.gemini_image_model,
            contents=prompt,
            config=config,
        ),
        timeout=timeout,
    )
    for part in response.parts or []:
        if part.inline_data and part.inline_data.data:
            return part.inline_data.data
    # Can happen when the prompt is blocked by the safety filter or the model only replies with text.
    raise ProviderError("gemini image: response contains no image")


async def embed(
    texts: list[str], task_type: EmbedTaskType = "RETRIEVAL_DOCUMENT"
) -> list[list[float]]:
    """Embeds a list of texts. Use RETRIEVAL_DOCUMENT for indexing, RETRIEVAL_QUERY for user questions."""
    if not texts:
        return []
    settings = get_settings()
    config = types.EmbedContentConfig(task_type=task_type)
    vectors: list[list[float]] = []
    for start in range(0, len(texts), _EMBED_BATCH_SIZE):
        batch = texts[start : start + _EMBED_BATCH_SIZE]
        response = await _call(
            "embed",
            get_client().aio.models.embed_content(
                model=settings.gemini_embedding_model,
                contents=batch,
                config=config,
            ),
        )
        embeddings = response.embeddings or []
        if len(embeddings) != len(batch) or any(not e.values for e in embeddings):
            raise ProviderError("gemini embed: embedding count does not match input")
        vectors.extend(e.values for e in embeddings)
    return vectors
