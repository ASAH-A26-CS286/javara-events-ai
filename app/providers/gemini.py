import asyncio
from collections.abc import Awaitable
from functools import lru_cache

import httpx
from google import genai
from google.genai import errors, types

from app.core.config import get_settings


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


async def _call[T](op: str, call: Awaitable[T]) -> T:
    """Runs one Gemini call with an overall timeout and wraps SDK errors in ProviderError."""
    settings = get_settings()
    try:
        async with asyncio.timeout(settings.upstream_timeout_seconds * 2 + 3):
            return await call
    except (TimeoutError, httpx.TimeoutException) as e:
        raise ProviderError(f"gemini {op} timeout") from e
    except errors.APIError as e:
        raise ProviderError(f"gemini {op} error {e.code}") from e
