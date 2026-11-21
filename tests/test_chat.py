from fastapi import status

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py

EVENT_CONTEXT = {
    "event_id": "evt_001",
    "title": "Masak Bareng Chef Andri",
    "date": "2026-12-05",
    "location": "Javara Store Kemang",
}


def _chat(client, text, channel="web", event_context=None):
    payload = {"text": text, "channel": channel}
    if event_context is not None:
        payload["event_context"] = event_context
    return client.post("/chat", json=payload, headers=HEADERS)


def test_chat_tanya_event_answers_from_event_context(client):
    response = _chat(
        client, "Kapan event masak bareng chef?", event_context=EVENT_CONTEXT
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["action"] == "answer"
    assert "Masak Bareng Chef Andri" in body["reply"]
    assert "2026-12-05" in body["reply"]
    assert "Javara Store Kemang" in body["reply"]


def test_chat_tanya_event_without_context_asks_which_event(client):
    response = _chat(client, "Kapan eventnya?")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == "tanya_event"
    assert body["action"] == "answer"
    assert "yang mana" in body["reply"]


def test_chat_cara_daftar_returns_template(client):
    response = _chat(client, "daftarnya gimana min?")

    body = response.json()
    assert body["intent"] == "cara_daftar"
    assert body["action"] == "answer"
    assert "formulir" in body["reply"]


def test_chat_info_javara_returns_template(client):
    response = _chat(client, "Javara jual apa aja sih?")

    body = response.json()
    assert body["intent"] == "info_javara"
    assert body["action"] == "answer"
    assert "Kemang" in body["reply"]


def test_chat_hubungi_admin_forwards_on_telegram(client):
    response = _chat(client, "Boleh ngomong sama orangnya?", channel="telegram")

    body = response.json()
    assert body["intent"] == "hubungi_admin"
    assert body["action"] == "forward_to_admin"


def test_chat_hubungi_admin_redirects_on_web(client):
    response = _chat(client, "Boleh ngomong sama orangnya?", channel="web")

    body = response.json()
    assert body["intent"] == "hubungi_admin"
    assert body["action"] == "redirect_to_telegram"


def test_chat_di_luar_konteks_declines_politely(client):
    response = _chat(client, "Siapa presiden Indonesia?")

    body = response.json()
    assert body["intent"] == "di_luar_konteks"
    assert body["action"] == "decline"


def test_chat_low_confidence_asks_for_clarification(client):
    response = _chat(client, "halo, mau tanya dong")

    body = response.json()
    assert body["action"] == "clarify"
    assert body["confidence"] < 0.60


def test_chat_rejects_invalid_channel(client):
    response = client.post(
        "/chat",
        json={"text": "halo", "channel": "sms"},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_rejects_empty_text(client):
    response = client.post(
        "/chat", json={"text": " ", "channel": "web"}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_chat_requires_api_key(client):
    response = client.post("/chat", json={"text": "halo", "channel": "web"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
