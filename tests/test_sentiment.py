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
    assert body["model_used"] == "mock"
    assert body["label"] == "Hasil klasifikasi model AI"


def test_predict_sentiment_negative(client):
    response = client.post(
        "/predict-sentiment",
        json={"text": "Kecewa, acaranya berantakan dan sepi."},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["sentiment"] == "negatif"


def test_predict_sentiment_accepts_event_id(client):
    response = client.post(
        "/predict-sentiment",
        json={"text": "Acaranya seru banget!", "event_id": "evt_001"},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["sentiment"] == "positif"


def test_predict_sentiment_rejects_empty_text(client):
    response = client.post("/predict-sentiment", json={"text": " "}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_sentiment_rejects_too_long_text(client):
    response = client.post(
        "/predict-sentiment", json={"text": "x" * 1001}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_sentiment_accepts_1000_chars(client):
    response = client.post(
        "/predict-sentiment", json={"text": "x" * 1000}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_200_OK


def test_predict_sentiment_requires_api_key(client):
    response = client.post("/predict-sentiment", json={"text": "seru!"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_predict_sentiment_batch_keeps_order(client):
    response = client.post(
        "/predict-sentiment/batch",
        json={
            "items": [
                {"id": "fb_001", "text": "Acaranya seru banget!"},
                {"id": "fb_002", "text": "Kecewa, acaranya berantakan."},
            ]
        },
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["model_used"] == "mock"
    assert [r["id"] for r in body["results"]] == ["fb_001", "fb_002"]
    assert body["results"][0]["sentiment"] == "positif"
    assert body["results"][1]["sentiment"] == "negatif"


def test_predict_sentiment_batch_rejects_empty_items(client):
    response = client.post(
        "/predict-sentiment/batch", json={"items": []}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_predict_sentiment_batch_rejects_over_100_items(client):
    response = client.post(
        "/predict-sentiment/batch",
        json={"items": [{"id": f"fb_{i}", "text": "seru!"} for i in range(101)]},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
