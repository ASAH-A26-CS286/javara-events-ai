from fastapi import status

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py


def test_predict_sentiment_positive(client):
    response = client.post(
        "/predict-sentiment",
        json={"text": "Acaranya seru banget, makanannya enak!"},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["sentiment"] == "positif"
    assert 0.0 <= body["confidence"] <= 1.0


def test_predict_sentiment_negative(client):
    response = client.post(
        "/predict-sentiment",
        json={"text": "Kecewa, acaranya berantakan dan sepi."},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["sentiment"] == "negatif"


def test_predict_sentiment_rejects_empty_text(client):
    response = client.post("/predict-sentiment", json={"text": " "}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_sentiment_requires_api_key(client):
    response = client.post("/predict-sentiment", json={"text": "seru!"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
