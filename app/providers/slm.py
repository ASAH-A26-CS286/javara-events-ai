"""Client for the self-hosted SLM (Ollama on Cloud Run, `slm/`).

The SLM service is deployed without public access: only identities with the
Cloud Run invoker role can call it. On Cloud Run this service proves its
identity with a Google ID token for the SLM URL, minted by the metadata
server and cached until shortly before it expires. A local Ollama needs no
token (SLM_USE_ID_TOKEN=false).

/chat falls back to Gemini on any SLM failure, so a wrong configuration would
otherwise go unnoticed. Errors that retrying cannot fix (model missing from
the image, invoker role missing) are logged at ERROR; transient ones (timeout,
5xx) are left to the fallback chain's WARNING.
"""

import asyncio
import logging
import time

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_METADATA_IDENTITY_URL = (
    "http://metadata.google.internal/computeMetadata/v1/"
    "instance/service-accounts/default/identity"
)
# Google ID tokens live 1 hour; refresh well before that.
_TOKEN_TTL_SECONDS = 50 * 60

# Same options as the prompt trial in eval/try_rag.py, so the trial measures
# what production runs. num_predict caps the answer (the prompt asks for at
# most 80 words); num_ctx fits the prompt with four retrieved chunks.
GENERATE_OPTIONS = {"temperature": 0.2, "num_ctx": 4096, "num_predict": 320}


class SlmError(Exception):
    """SLM unreachable, rejected the call, or returned no text."""


class SlmConfigError(SlmError):
    """Wrong configuration on either side; retrying will not help."""


# Ollama answers 404 when the requested model is not in the image.
_CONFIG_HINTS = {
    401: "ID token rejected: check SLM_USE_ID_TOKEN and the SLM service URL",
    403: "caller lacks roles/run.invoker on the SLM service",
    404: "model not in the SLM image: SLM_MODEL must match the image build",
}


class _TokenCache:
    def __init__(self) -> None:
        self._token: str | None = None
        self._audience: str | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()

    async def get(self, audience: str) -> str:
        async with self._lock:
            now = time.monotonic()
            if self._token and self._audience == audience and now < self._expires_at:
                return self._token
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(
                    _METADATA_IDENTITY_URL,
                    params={"audience": audience},
                    headers={"Metadata-Flavor": "Google"},
                )
            if response.status_code != 200 or not response.text:
                raise SlmError(f"id token: metadata server {response.status_code}")
            self._token = response.text.strip()
            self._audience = audience
            self._expires_at = now + _TOKEN_TTL_SECONDS
            return self._token

    def clear(self) -> None:
        self._token, self._audience, self._expires_at = None, None, 0.0


_tokens = _TokenCache()


def is_configured() -> bool:
    return get_settings().slm_url is not None


def _base_url() -> str:
    url = get_settings().slm_url
    if url is None:
        raise SlmError("SLM_URL is not set")
    return str(url).rstrip("/")


async def generate(
    prompt: str,
    *,
    model: str | None = None,
    base_url: str | None = None,
    timeout: float = 60.0,
    extra_options: dict | None = None,
) -> str:
    """One non-streaming completion from Ollama's /api/generate.

    model/base_url default to SLM_MODEL/SLM_URL; the eval scripts pass their
    own to try candidates on a local Ollama. The caller also bounds the
    whole call (token + request) with its own timeout.
    """
    settings = get_settings()
    url = (base_url or _base_url()).rstrip("/")
    headers = {}
    if settings.slm_use_id_token and base_url is None:
        headers["Authorization"] = f"Bearer {await _tokens.get(url)}"

    payload = {
        "model": model or settings.slm_model,
        "prompt": prompt,
        "stream": False,
        "options": {**GENERATE_OPTIONS, **(extra_options or {})},
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{url}/api/generate", json=payload, headers=headers
            )
    except httpx.TimeoutException as e:
        raise SlmError("slm timeout") from e
    except httpx.HTTPError as e:
        raise SlmError(f"slm unreachable: {type(e).__name__}") from e

    status = response.status_code
    if status in (401, 403):
        # A rejected token will not become valid by retrying with it.
        _tokens.clear()
    if status in _CONFIG_HINTS:
        logger.error(
            "slm misconfigured (%d): %s",
            status,
            _CONFIG_HINTS[status],
            extra={
                "op": "slm",
                "status": status,
                "slm_url": url,
                "slm_model": payload["model"],
                "detail": _error_detail(response),
            },
        )
        raise SlmConfigError(f"slm error {status}")
    if status != 200:
        raise SlmError(f"slm error {status}")
    try:
        text = response.json().get("response", "")
    except ValueError as e:
        raise SlmError("slm returned invalid JSON") from e
    if not text.strip():
        raise SlmError("slm returned an empty response")
    return text


def _error_detail(response: httpx.Response) -> str:
    """Ollama's own error message, e.g. "model 'x' not found"; short."""
    try:
        detail = response.json().get("error", "")
    except ValueError:
        detail = response.text
    return str(detail)[:200]


def log_configuration() -> None:
    """One startup line saying where SLM calls go, to check after a deploy."""
    settings = get_settings()
    if settings.slm_url is None:
        logger.info(
            "SLM not configured: info_javara answers start with Gemini",
            extra={"op": "slm", "slm_configured": False},
        )
        return
    logger.info(
        "SLM configured: %s at %s",
        settings.slm_model,
        settings.slm_url,
        extra={
            "op": "slm",
            "slm_configured": True,
            "slm_url": str(settings.slm_url),
            "slm_model": settings.slm_model,
            "slm_use_id_token": settings.slm_use_id_token,
        },
    )
