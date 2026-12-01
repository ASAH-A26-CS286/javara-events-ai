"""Ollama client: request shape, error mapping, and the Cloud Run ID token."""

import logging

import httpx
import pytest

from app.core.config import get_settings
from app.providers import slm

SLM_URL = "https://javara-events-slm.test"
METADATA_HOST = "metadata.google.internal"


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setenv("SLM_URL", SLM_URL)
    get_settings.cache_clear()
    slm._tokens.clear()
    yield
    slm._tokens.clear()
    get_settings.cache_clear()


@pytest.fixture
def transport(monkeypatch):
    """Route every httpx.AsyncClient through a handler; record the requests."""
    state = {"requests": [], "handler": None}

    def handle(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        return state["handler"](request)

    real = httpx.AsyncClient

    def client(*args, **kwargs):
        return real(*args, transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return state


def _ollama_ok(text="Halo dari SLM."):
    def handler(request):
        if request.url.host == METADATA_HOST:
            return httpx.Response(200, text="id-token-1")
        return httpx.Response(200, json={"response": text, "done": True})

    return handler


@pytest.mark.asyncio
async def test_generate_posts_prompt_to_ollama(transport):
    transport["handler"] = _ollama_ok()

    text = await slm.generate("Pertanyaan?")

    assert text == "Halo dari SLM."
    [request] = transport["requests"]
    assert str(request.url) == f"{SLM_URL}/api/generate"
    assert "authorization" not in request.headers  # local Ollama: no token
    body = httpx.Response(200, content=request.content).json()
    assert body["model"] == get_settings().slm_model
    assert body["prompt"] == "Pertanyaan?"
    assert body["stream"] is False
    assert body["options"]["temperature"] == 0.2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(404, json={"error": "model not found"}),
        httpx.Response(200, json={"response": "  "}),
        httpx.Response(200, text="not json"),
    ],
)
async def test_generate_raises_slm_error(transport, response):
    transport["handler"] = lambda request: response

    with pytest.raises(slm.SlmError):
        await slm.generate("Pertanyaan?")


@pytest.mark.asyncio
async def test_unreachable_slm_raises_slm_error(transport):
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    transport["handler"] = refuse

    with pytest.raises(slm.SlmError, match="unreachable"):
        await slm.generate("Pertanyaan?")


@pytest.mark.asyncio
async def test_id_token_is_sent_and_cached(transport, monkeypatch):
    monkeypatch.setenv("SLM_USE_ID_TOKEN", "true")
    get_settings.cache_clear()
    transport["handler"] = _ollama_ok()

    await slm.generate("satu")
    await slm.generate("dua")

    metadata = [r for r in transport["requests"] if r.url.host == METADATA_HOST]
    calls = [r for r in transport["requests"] if r.url.host != METADATA_HOST]
    assert len(metadata) == 1  # second call reuses the cached token
    assert metadata[0].url.params["audience"] == SLM_URL
    assert metadata[0].headers["Metadata-Flavor"] == "Google"
    assert all(r.headers["Authorization"] == "Bearer id-token-1" for r in calls)


@pytest.mark.asyncio
async def test_rejected_token_is_dropped(transport, monkeypatch):
    monkeypatch.setenv("SLM_USE_ID_TOKEN", "true")
    get_settings.cache_clear()

    def forbidden(request):
        if request.url.host == METADATA_HOST:
            return httpx.Response(200, text="stale-token")
        return httpx.Response(403)

    transport["handler"] = forbidden
    with pytest.raises(slm.SlmError, match="403"):
        await slm.generate("satu")

    transport["handler"] = _ollama_ok()
    await slm.generate("dua")
    metadata = [r for r in transport["requests"] if r.url.host == METADATA_HOST]
    assert len(metadata) == 2  # fetched again after the 403


@pytest.mark.asyncio
async def test_explicit_base_url_skips_the_token(transport, monkeypatch):
    # The eval scripts call a local Ollama even where SLM_USE_ID_TOKEN is on.
    monkeypatch.setenv("SLM_USE_ID_TOKEN", "true")
    get_settings.cache_clear()
    transport["handler"] = _ollama_ok()

    await slm.generate("Pertanyaan?", base_url="http://localhost:11434", model="m")

    [request] = transport["requests"]
    assert request.url.host == "localhost"
    assert "authorization" not in request.headers


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "hint"),
    [(404, "SLM_MODEL must match"), (403, "run.invoker"), (401, "ID token")],
)
async def test_config_errors_are_logged_at_error(transport, caplog, status, hint):
    transport["handler"] = lambda request: httpx.Response(
        status, json={"error": "model 'gemma4:e2b' not found"}
    )

    with (
        caplog.at_level(logging.WARNING, logger="app.providers.slm"),
        pytest.raises(slm.SlmConfigError),
    ):
        await slm.generate("Pertanyaan?")

    [record] = caplog.records
    assert record.levelno == logging.ERROR
    assert hint in record.getMessage()
    assert record.slm_model == get_settings().slm_model
    assert "not found" in record.detail


@pytest.mark.asyncio
async def test_transient_errors_are_not_logged_here(transport, caplog):
    # 5xx and timeouts are the fallback chain's business (WARNING there).
    transport["handler"] = lambda request: httpx.Response(503)

    with (
        caplog.at_level(logging.WARNING, logger="app.providers.slm"),
        pytest.raises(slm.SlmError) as excinfo,
    ):
        await slm.generate("Pertanyaan?")

    assert not isinstance(excinfo.value, slm.SlmConfigError)
    assert caplog.records == []


def test_startup_log_names_the_model(caplog):
    with caplog.at_level(logging.INFO, logger="app.providers.slm"):
        slm.log_configuration()

    [record] = caplog.records
    assert record.slm_configured is True
    assert record.slm_model == get_settings().slm_model
    assert record.slm_url.startswith(SLM_URL)
