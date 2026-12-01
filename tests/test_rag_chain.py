"""info_javara answer chain: retrieval -> SLM -> Gemini -> template.

The index is built from tests/fixtures/kb with fake embeddings; the SLM and
Gemini are replaced with fakes, so no test leaves the process.
"""

import asyncio
import time

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.providers import gemini, slm
from app.schemas.chat import EventContext
from app.services import rag
from tests.test_rag import EMBED_MODEL, KEMANG_EVENT, _build, _fake_embed

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py
QUESTION = "Javara Store Kemang jam buka toko"
CONTEXT = EventContext(upcoming_events=[KEMANG_EVENT])
SLM_ANSWER = "Javara Store Kemang buka setiap hari pukul 09.00 sampai 21.00 WIB."
GEMINI_ANSWER = "Toko buka pukul 09.00 sampai 21.00 WIB setiap hari."


@pytest.fixture
def env(monkeypatch):
    """Set environment variables and reload settings; undone after the test."""

    def apply(**values):
        for key, value in values.items():
            monkeypatch.setenv(key.upper(), str(value))
        get_settings.cache_clear()
        return get_settings()

    yield apply
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def index(tmp_path, monkeypatch):
    monkeypatch.setattr(gemini, "embed", _fake_embed)
    await _build(tmp_path)
    return rag.RagIndex.open(tmp_path, EMBED_MODEL)


class Fake:
    """Stands in for one provider call; records the prompts it receives."""

    def __init__(self, result="", *, delay: float = 0.0):
        self.result = result
        self.delay = delay
        self.prompts: list[str] = []

    async def __call__(self, prompt, **kwargs):
        self.prompts.append(prompt)
        if self.delay:
            await asyncio.sleep(self.delay)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


@pytest.fixture
def providers(monkeypatch):
    fakes = {"slm": Fake(SLM_ANSWER), "gemini": Fake(GEMINI_ANSWER)}
    monkeypatch.setattr(slm, "generate", fakes["slm"])
    monkeypatch.setattr(gemini, "generate_text", fakes["gemini"])
    return fakes


async def _answer(index, settings, question=QUESTION, deadline=27.0):
    return await rag.answer_question(
        question, CONTEXT, index, settings, deadline=deadline
    )


# ------------------------------------------------------------ happy path


@pytest.mark.asyncio
async def test_slm_answers_first(index, providers, env):
    settings = env(slm_url="http://slm.test")

    result = await _answer(index, settings)

    assert result.model_used == settings.slm_model
    assert result.fallback_used is False
    assert result.answered is True
    body, invitation = result.reply.split("\n\n")
    assert body == SLM_ANSWER
    assert "Kelas Sambal Nusantara" in invitation
    assert providers["gemini"].prompts == []
    # The prompt carries the retrieved chunk, not only the question.
    assert "Jam buka" in providers["slm"].prompts[0]


@pytest.mark.asyncio
async def test_slm_no_answer_marker_is_a_valid_answer(index, providers, env):
    settings = env(slm_url="http://slm.test")
    providers["slm"].result = "[TIDAK_TAHU]"

    result = await _answer(index, settings)

    assert result.model_used == settings.slm_model
    assert result.fallback_used is False
    assert result.answered is False
    assert result.reply.startswith(rag.NO_ANSWER_REPLY)
    assert providers["gemini"].prompts == []


# -------------------------------------------------------------- fallback


@pytest.mark.asyncio
async def test_slm_error_falls_back_to_gemini(index, providers, env):
    settings = env(slm_url="http://slm.test")
    providers["slm"].result = slm.SlmError("slm error 503")

    result = await _answer(index, settings)

    assert result.model_used == settings.gemini_model
    assert result.fallback_used is True
    assert result.reply.startswith(GEMINI_ANSWER)
    # Same prompt for both models.
    assert providers["gemini"].prompts == providers["slm"].prompts


@pytest.mark.asyncio
async def test_unusable_slm_output_falls_back_to_gemini(index, providers, env):
    settings = env(slm_url="http://slm.test")
    providers["slm"].result = " ** \n "

    result = await _answer(index, settings)

    assert result.model_used == settings.gemini_model
    assert result.fallback_used is True


@pytest.mark.asyncio
async def test_slow_slm_times_out_then_gemini(index, providers, env):
    settings = env(slm_url="http://slm.test", rag_slm_timeout_seconds=0.05)
    providers["slm"].delay = 1.0

    started = time.perf_counter()
    result = await _answer(index, settings)

    assert result.model_used == settings.gemini_model
    assert time.perf_counter() - started < 0.5


@pytest.mark.asyncio
async def test_all_llms_fail_returns_busy_template(index, providers, env):
    settings = env(slm_url="http://slm.test")
    providers["slm"].result = slm.SlmError("slm timeout")
    providers["gemini"].result = gemini.ProviderError("gemini text error 429")

    result = await _answer(index, settings)

    assert result.model_used == rag.TEMPLATE_MODEL
    assert result.fallback_used is True
    assert result.answered is False
    assert result.reply.startswith(rag.BUSY_REPLY)
    assert "Kelas Sambal Nusantara" in result.reply


@pytest.mark.asyncio
async def test_deadline_caps_the_whole_chain(index, providers, env):
    settings = env(slm_url="http://slm.test")
    providers["slm"].delay = 1.0
    providers["gemini"].delay = 1.0

    started = time.perf_counter()
    result = await _answer(index, settings, deadline=0.2)

    assert time.perf_counter() - started < 0.6
    assert result.model_used == rag.TEMPLATE_MODEL
    assert result.fallback_used is True


@pytest.mark.asyncio
async def test_without_slm_url_gemini_is_the_first_step(index, providers, env):
    settings = get_settings()
    assert settings.slm_url is None  # not set in tests

    result = await _answer(index, settings)

    assert providers["slm"].prompts == []
    assert result.model_used == settings.gemini_model
    assert result.fallback_used is False


# ------------------------------------------------------ before the LLM


@pytest.mark.asyncio
async def test_no_relevant_chunk_skips_the_llm(index, providers, env):
    settings = env(slm_url="http://slm.test", rag_max_distance=0.01)

    result = await _answer(index, settings, question="harga laptop gaming")

    assert providers["slm"].prompts == providers["gemini"].prompts == []
    assert result.model_used == rag.TEMPLATE_MODEL
    assert result.fallback_used is False
    assert result.reply.startswith(rag.NO_ANSWER_REPLY)


@pytest.mark.asyncio
async def test_missing_index_returns_busy_template(providers, env):
    result = await _answer(None, env(slm_url="http://slm.test"))

    assert providers["slm"].prompts == []
    assert result.model_used == rag.TEMPLATE_MODEL
    assert result.fallback_used is True
    assert result.reply.startswith(rag.BUSY_REPLY)


@pytest.mark.asyncio
async def test_embedding_failure_returns_busy_template(
    index, providers, env, monkeypatch
):
    async def broken(texts, task_type="RETRIEVAL_QUERY"):
        raise gemini.ProviderError("gemini embed error 429")

    monkeypatch.setattr(gemini, "embed", broken)

    result = await _answer(index, env(slm_url="http://slm.test"))

    assert providers["slm"].prompts == []
    assert result.model_used == rag.TEMPLATE_MODEL
    assert result.fallback_used is True


# ------------------------------------------------------------- via /chat


@pytest.mark.asyncio
async def test_chat_endpoint_answers_info_javara_with_rag(
    tmp_path, monkeypatch, providers, env
):
    monkeypatch.setattr(gemini, "embed", _fake_embed)
    await _build(tmp_path)
    # Fake embeddings put this question far from every chunk; this test is
    # about the /chat wiring, not the distance cut-off.
    settings = env(chroma_dir=tmp_path, slm_url="http://slm.test", rag_max_distance=1)

    with TestClient(create_app()) as client:
        response = client.post(
            "/chat",
            json={
                # Phrased so the keyword mock classifies it as info_javara.
                "message": "Javara jual apa aja sih?",
                "channel": "web",
                "session_id": "web_3f2b8c1e-7a4d-4e2b-9c11-5d0e6f7a8b9c",
                "event_context": {"upcoming_events": [KEMANG_EVENT]},
            },
            headers=HEADERS,
        )

    body = response.json()
    assert response.status_code == 200
    assert body["intent"] == "info_javara"
    assert body["route"] == "rag"
    assert body["model_used"] == settings.slm_model
    assert body["fallback_used"] is False
    assert body["escalate_to_admin"] is False
    assert body["reply"].startswith(SLM_ANSWER)
    assert len(body["reply"]) <= rag.MAX_REPLY_CHARS
