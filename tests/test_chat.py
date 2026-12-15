import pytest
from fastapi import status

from app.schemas.intent import Intent, PredictIntentResponse

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py


class FakeIntentClassifier:
    """Deterministic stand-in for the trained intent model (threshold 0.30)."""

    model_name = "tfidf-logreg"
    model_version = "tfidf-logreg-v1"
    threshold = 0.30

    def predict(self, text: str) -> PredictIntentResponse:
        lowered = text.lower()
        if "presiden" in lowered:
            intent, confidence = Intent.DI_LUAR_KONTEKS, 0.92
        elif "halo" in lowered:
            intent, confidence = Intent.DI_LUAR_KONTEKS, 0.20
        elif "daftar" in lowered:
            intent, confidence = Intent.CARA_DAFTAR, 0.90
        elif "jual" in lowered:
            intent, confidence = Intent.INFO_JAVARA, 0.90
        elif "ngomong" in lowered or "orangnya" in lowered:
            intent, confidence = Intent.HUBUNGI_ADMIN, 0.90
        elif "event" in lowered or "kapan" in lowered:
            intent, confidence = Intent.TANYA_EVENT, 0.90
        else:
            intent, confidence = Intent.DI_LUAR_KONTEKS, 0.90
        rest = (1.0 - confidence) / (len(Intent) - 1)
        scores = {
            member.value: (confidence if member is intent else rest)
            for member in Intent
        }
        return PredictIntentResponse(
            intent=intent,
            confidence=confidence,
            is_confident=confidence >= self.threshold,
            threshold=self.threshold,
            model_used=self.model_version,
            scores=scores,
        )


@pytest.fixture(autouse=True)
def fake_intent_classifier(client):
    client.app.state.intent_classifier = FakeIntentClassifier()
    client.app.state.models_loaded = {
        **getattr(client.app.state, "models_loaded", {}),
        "intent": True,
    }


CURRENT_EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi",
    "status": "published",
    "registration_url": "https://javara-events.web.app/events/evt_001",
}

UPCOMING = [
    {
        "id": "evt_001",
        "title": "Workshop Fermentasi Pangan Nusantara",
        "scheduled_at": "2026-12-05T03:00:00Z",
        "location_name": "Javara Store Kemang, Jakarta Selatan",
        "registration_url": "https://javara-events.web.app/events/evt_001",
    }
]

EMPTY_CONTEXT = {
    "current_event": None,
    "registered_events": [],
    "upcoming_events": [],
}

# 2026-12-05T03:00:00Z in WIB.
WIB_DATE = "Sabtu, 5 Desember 2026 pukul 10.00 WIB"


def _chat(
    client,
    message,
    channel="web",
    session_id="web_3f2b8c1e-7a4d-4e2b-9c11-5d0e6f7a8b9c",
    event_context=None,
    telegram_chat_id=None,
):
    payload = {
        "message": message,
        "channel": channel,
        "session_id": session_id,
        "event_context": event_context if event_context is not None else EMPTY_CONTEXT,
    }
    if telegram_chat_id is not None:
        payload["telegram_chat_id"] = telegram_chat_id
    return client.post("/chat", json=payload, headers=HEADERS)


def test_chat_tanya_event_answers_from_current_event(client):
    response = _chat(
        client,
        "Kapan event masak bareng chef?",
        event_context={**EMPTY_CONTEXT, "current_event": CURRENT_EVENT},
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["route"] == "event_context"
    assert body["model_used"] == "rule-based"
    assert body["is_confident"] is True
    assert body["escalate_to_admin"] is False
    assert body["fallback_used"] is False
    assert isinstance(body["latency_ms"], int) and body["latency_ms"] >= 0
    assert "Workshop Fermentasi Pangan Nusantara" in body["reply"]
    assert WIB_DATE in body["reply"]
    assert "Javara Store Kemang, Jakarta Selatan" in body["reply"]
    assert "https://javara-events.web.app/events/evt_001" in body["reply"]


def test_chat_tanya_event_lists_upcoming_without_current(client):
    response = _chat(
        client,
        "Ada event apa aja minggu ini?",
        event_context={**EMPTY_CONTEXT, "upcoming_events": UPCOMING},
    )

    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["route"] == "event_context"
    assert "Workshop Fermentasi Pangan Nusantara" in body["reply"]
    assert WIB_DATE in body["reply"]


def test_chat_tanya_event_without_context_asks_which_event(client):
    response = _chat(client, "Kapan eventnya?")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["route"] == "event_context"
    assert "yang mana" in body["reply"]


def test_chat_cara_daftar_returns_template(client):
    response = _chat(client, "daftarnya gimana min?")

    body = response.json()
    assert body["intent"] == "cara_daftar"
    assert body["route"] == "template"
    assert body["model_used"] == "template"
    assert "formulir" in body["reply"]


def test_chat_cara_daftar_includes_registration_link(client):
    response = _chat(
        client,
        "daftarnya gimana min?",
        event_context={**EMPTY_CONTEXT, "current_event": CURRENT_EVENT},
    )

    body = response.json()
    assert "https://javara-events.web.app/events/evt_001" in body["reply"]


def test_chat_info_javara_without_index_falls_back_to_template(client):
    # conftest points CHROMA_DIR nowhere, so the RAG chain has no index.
    response = _chat(client, "Javara jual apa aja sih?")

    body = response.json()
    assert body["intent"] == "info_javara"
    assert body["route"] == "rag"
    assert body["model_used"] == "template"
    assert body["fallback_used"] is True
    assert "sedang sibuk" in body["reply"]
    assert "admin" in body["reply"]


def test_chat_info_javara_invites_to_nearest_event(client):
    response = _chat(
        client,
        "Javara jual apa aja sih?",
        event_context={**EMPTY_CONTEXT, "upcoming_events": UPCOMING},
    )

    body = response.json()
    assert "event terdekat" in body["reply"]
    assert "Workshop Fermentasi Pangan Nusantara" in body["reply"]


def test_chat_hubungi_admin_escalates_on_telegram(client):
    response = _chat(
        client,
        "Boleh ngomong sama orangnya?",
        channel="telegram",
        session_id="tg_123456789",
        telegram_chat_id=123456789,
    )

    body = response.json()
    assert body["intent"] == "hubungi_admin"
    assert body["route"] == "escalate"
    assert body["escalate_to_admin"] is True


def test_chat_hubungi_admin_redirects_on_web(client):
    response = _chat(client, "Boleh ngomong sama orangnya?", channel="web")

    body = response.json()
    assert body["intent"] == "hubungi_admin"
    assert body["route"] == "escalate"
    assert body["escalate_to_admin"] is False
    assert "Telegram" in body["reply"]


def test_chat_di_luar_konteks_declines_politely(client):
    response = _chat(client, "Siapa presiden Indonesia?")

    body = response.json()
    assert body["intent"] == "di_luar_konteks"
    assert body["route"] == "out_of_scope"


def test_chat_low_confidence_asks_for_clarification(client):
    response = _chat(client, "halo, mau tanya dong")

    body = response.json()
    assert body["route"] == "clarification"
    assert body["is_confident"] is False
    assert body["confidence"] < 0.30
    assert body["intent"] == "di_luar_konteks"
    assert "ditulis ulang" in body["reply"]


def test_chat_rejects_invalid_channel(client):
    response = client.post(
        "/chat",
        json={
            "message": "halo",
            "channel": "sms",
            "session_id": "web_abc",
            "event_context": EMPTY_CONTEXT,
        },
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_rejects_empty_message(client):
    response = client.post(
        "/chat",
        json={
            "message": " ",
            "channel": "web",
            "session_id": "web_abc",
            "event_context": EMPTY_CONTEXT,
        },
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_rejects_too_long_message(client):
    response = client.post(
        "/chat",
        json={
            "message": "x" * 501,
            "channel": "web",
            "session_id": "web_abc",
            "event_context": EMPTY_CONTEXT,
        },
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_rejects_missing_session_id(client):
    response = client.post(
        "/chat",
        json={
            "message": "halo",
            "channel": "web",
            "event_context": EMPTY_CONTEXT,
        },
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_rejects_missing_event_context(client):
    response = client.post(
        "/chat",
        json={"message": "halo", "channel": "web", "session_id": "web_abc"},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_requires_api_key(client):
    response = client.post(
        "/chat",
        json={
            "message": "halo",
            "channel": "web",
            "session_id": "web_abc",
            "event_context": EMPTY_CONTEXT,
        },
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_chat_returns_503_when_model_not_ready(client):
    client.app.state.intent_classifier = None
    client.app.state.models_loaded = {
        **client.app.state.models_loaded,
        "intent": False,
    }

    response = _chat(client, "Kapan eventnya?")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json()["error"]["code"] == "MODEL_NOT_READY"


def test_chat_returns_500_without_leaking_inference_error(client):
    class BrokenClassifier(FakeIntentClassifier):
        def predict(self, text: str) -> PredictIntentResponse:
            raise RuntimeError("SECRET_INTERNAL_TRACEBACK_TOKEN")

    client.app.state.intent_classifier = BrokenClassifier()

    response = _chat(client, "Kapan eventnya?")

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "SECRET_INTERNAL_TRACEBACK_TOKEN" not in response.text


# Keyed by intent value, the shape PredictIntentResponse.scores has.
NEAR_TIE_SCORES = {
    "info_javara": 0.42,
    "tanya_event": 0.30,
    "cara_daftar": 0.10,
    "hubungi_admin": 0.09,
    "di_luar_konteks": 0.09,
}


def _prediction(scores: dict[str, float], threshold: float = 0.30):
    top = max(scores, key=scores.__getitem__)
    return PredictIntentResponse(
        intent=Intent(top),
        confidence=scores[top],
        is_confident=scores[top] >= threshold,
        threshold=threshold,
        model_used="tfidf-logreg-v1",
        scores=dict(scores),
    )


class ScoredIntentClassifier(FakeIntentClassifier):
    """Returns fixed scores, whatever the text."""

    def __init__(self, scores: dict[str, float]):
        self._scores = scores

    def predict(self, text: str) -> PredictIntentResponse:
        return _prediction(self._scores, self.threshold)


def test_event_guard_redirects_info_javara_near_tie_with_event_word():
    from app.services.chat import apply_event_guard

    guarded = apply_event_guard(
        "Kapan workshop Javara diadakan?", _prediction(NEAR_TIE_SCORES)
    )
    assert guarded.intent is Intent.TANYA_EVENT
    assert guarded.confidence == 0.30
    assert guarded.is_confident is True
    assert guarded.guarded is True


def test_event_guard_redirects_di_luar_konteks_near_tie_with_event_word():
    from app.services.chat import apply_event_guard

    scores = {
        "di_luar_konteks": 0.31,
        "tanya_event": 0.25,
        "info_javara": 0.20,
        "cara_daftar": 0.13,
        "hubungi_admin": 0.11,
    }
    guarded = apply_event_guard("Ada event apa aja minggu ini?", _prediction(scores))
    assert guarded.intent is Intent.TANYA_EVENT
    assert guarded.confidence == 0.25
    assert guarded.is_confident is True


def test_event_guard_detects_slang_event_words():
    from app.services.chat import apply_event_guard

    # "jdwl" and "kpn" only match after preprocessing ("jadwal", "kapan").
    guarded = apply_event_guard("jdwl wrkshp javara kpn?", _prediction(NEAR_TIE_SCORES))
    assert guarded.intent is Intent.TANYA_EVENT


def test_event_guard_keeps_intent_without_event_word():
    from app.services.chat import apply_event_guard

    guarded = apply_event_guard("Javara itu toko apa?", _prediction(NEAR_TIE_SCORES))
    assert guarded.intent is Intent.INFO_JAVARA
    assert guarded.confidence == 0.42
    assert guarded.guarded is False


def test_event_guard_keeps_intent_when_margin_is_wide():
    from app.services.chat import apply_event_guard

    scores = {**NEAR_TIE_SCORES, "info_javara": 0.60, "tanya_event": 0.12}
    guarded = apply_event_guard("Kapan workshop Javara diadakan?", _prediction(scores))
    assert guarded.intent is Intent.INFO_JAVARA


def test_event_guard_needs_tanya_event_as_runner_up():
    from app.services.chat import apply_event_guard

    scores = {**NEAR_TIE_SCORES, "tanya_event": 0.09, "cara_daftar": 0.30}
    guarded = apply_event_guard("Kapan workshop Javara diadakan?", _prediction(scores))
    assert guarded.intent is Intent.INFO_JAVARA


def test_event_guard_ignores_other_intents():
    from app.services.chat import apply_event_guard

    scores = {
        "cara_daftar": 0.40,
        "tanya_event": 0.35,
        "info_javara": 0.10,
        "hubungi_admin": 0.08,
        "di_luar_konteks": 0.07,
    }
    guarded = apply_event_guard(
        "Kapan pendaftaran workshop dibuka?", _prediction(scores)
    )
    assert guarded.intent is Intent.CARA_DAFTAR


def test_event_guard_keeps_low_top_score_unconfident():
    from app.services.chat import apply_event_guard

    scores = {
        "di_luar_konteks": 0.24,
        "tanya_event": 0.23,
        "info_javara": 0.20,
        "cara_daftar": 0.17,
        "hubungi_admin": 0.16,
    }
    guarded = apply_event_guard("acara wiken ini apa?", _prediction(scores))
    assert guarded.intent is Intent.TANYA_EVENT
    assert guarded.is_confident is False


def test_chat_answers_redirected_event_question_from_event_context(client):
    # tanya_event scores 0.25 (below 0.30); routing follows the top score.
    client.app.state.intent_classifier = ScoredIntentClassifier(
        {
            **NEAR_TIE_SCORES,
            "info_javara": 0.47,
            "tanya_event": 0.25,
            "cara_daftar": 0.05,
        }
    )

    response = _chat(
        client,
        "Kapan workshop Javara diadakan?",
        event_context={**EMPTY_CONTEXT, "current_event": CURRENT_EVENT},
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["route"] == "event_context"
    assert body["confidence"] == 0.25
    assert body["is_confident"] is True
    assert "Workshop Fermentasi Pangan Nusantara" in body["reply"]


def test_chat_keeps_info_javara_near_tie_without_event_word(client):
    client.app.state.intent_classifier = ScoredIntentClassifier(NEAR_TIE_SCORES)

    response = _chat(client, "Javara itu toko apa?")

    body = response.json()
    assert body["intent"] == "info_javara"
    assert body["route"] == "rag"


def test_chat_redirected_but_unsure_asks_for_clarification(client):
    client.app.state.intent_classifier = ScoredIntentClassifier(
        {
            "di_luar_konteks": 0.24,
            "tanya_event": 0.23,
            "info_javara": 0.20,
            "cara_daftar": 0.17,
            "hubungi_admin": 0.16,
        }
    )

    response = _chat(client, "acara wiken ini apa?")

    body = response.json()
    assert body["route"] == "clarification"
    assert body["is_confident"] is False
