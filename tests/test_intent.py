import pytest
from fastapi import status

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py

INTENT_CASES = [
    ("Kapan event masak bareng chef?", "tanya_event"),
    ("daftarnya gimana min?", "cara_daftar"),
    ("Javara jual apa aja sih?", "info_javara"),
    ("Boleh ngomong sama orangnya?", "hubungi_admin"),
    ("Siapa presiden Indonesia?", "di_luar_konteks"),
]

ALL_INTENTS = {
    "tanya_event",
    "cara_daftar",
    "info_javara",
    "hubungi_admin",
    "di_luar_konteks",
}


@pytest.mark.parametrize("text,expected", INTENT_CASES)
def test_predict_intent_routes_each_intent(client, text, expected):
    response = client.post("/predict-intent", json={"text": text}, headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["intent"] == expected
    assert 0.0 <= body["confidence"] <= 1.0
    assert body["is_confident"] is True
    assert body["threshold"] == 0.60
    assert body["model_used"] == "mock"
    assert set(body["scores"]) == ALL_INTENTS
    assert body["scores"][expected] == pytest.approx(body["confidence"])
    assert sum(body["scores"].values()) == pytest.approx(1.0)


def test_predict_intent_no_match_is_not_confident(client):
    response = client.post(
        "/predict-intent", json={"text": "halo, mau tanya dong"}, headers=HEADERS
    )

    body = response.json()
    assert body["intent"] == "di_luar_konteks"
    assert body["confidence"] < 0.60
    assert body["is_confident"] is False


def test_predict_intent_rejects_empty_text(client):
    response = client.post("/predict-intent", json={"text": "   "}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_intent_rejects_missing_text(client):
    response = client.post("/predict-intent", json={}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_intent_rejects_too_long_text(client):
    response = client.post("/predict-intent", json={"text": "x" * 501}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_intent_accepts_500_chars(client):
    response = client.post("/predict-intent", json={"text": "x" * 500}, headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK


def test_predict_intent_requires_api_key(client):
    response = client.post("/predict-intent", json={"text": "halo"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_predict_intent_rejects_wrong_api_key(client):
    response = client.post(
        "/predict-intent",
        json={"text": "halo"},
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
