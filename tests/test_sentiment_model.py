"""Pytest suite verifying WBS 9.2.1 sentiment artifacts and FastAPI contract."""

from __future__ import annotations

from app.api.routes import sentiment as sentiment_routes
from app.ml.sentiment_classifier import (
    DEFAULT_SENTIMENT_MODEL_DIR,
    SentimentModelLoadError,
    load_sentiment_classifier,
)
from app.schemas.sentiment import Sentiment

HEADERS = {"X-API-Key": "test-internal-key"}


def test_sentiment_artifacts_load_and_verify() -> None:
    service = load_sentiment_classifier(DEFAULT_SENTIMENT_MODEL_DIR)
    assert service.model_used == "tfidf-logreg-sentiment-v1"
    pred = service.predict("Workshopnya seru banget, pemateri komunikatif dan rapi.")
    assert pred.sentiment in {Sentiment.POSITIVE, Sentiment.NEGATIVE}
    assert 0.0 <= pred.confidence <= 1.0


def test_predict_sentiment_single_endpoint(client) -> None:
    resp = client.post(
        "/predict-sentiment",
        json={
            "text": "Antrean registrasi lama banget dan sound system sering putus.",
            "event_id": "evt-001",
        },
        headers=HEADERS,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["sentiment"] in {"positive", "negative"}
    assert 0.0 <= body["confidence"] <= 1.0
    assert body["model_used"] == "tfidf-logreg-sentiment-v1"


def test_predict_sentiment_batch_preserves_order(client) -> None:
    items = [
        {"id": "fb-001", "text": "Acaranya menyenangkan dan tempatnya nyaman banget."},
        {"id": "fb-002", "text": "Kecewa, jadwalnya molor dan ruangan terasa pengap."},
    ]
    resp = client.post(
        "/predict-sentiment/batch", json={"items": items}, headers=HEADERS
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_used"] == "tfidf-logreg-sentiment-v1"
    assert [r["id"] for r in body["results"]] == ["fb-001", "fb-002"]
    for row in body["results"]:
        assert row["sentiment"] in {"positive", "negative"}
        assert 0.0 <= row["confidence"] <= 1.0


def test_predict_sentiment_model_not_ready(client, monkeypatch) -> None:
    def _raise() -> None:
        raise SentimentModelLoadError("artifact missing")

    monkeypatch.setattr(sentiment_routes, "get_sentiment_classifier", _raise)

    single = client.post(
        "/predict-sentiment", json={"text": "Acaranya seru."}, headers=HEADERS
    )
    batch = client.post(
        "/predict-sentiment/batch",
        json={"items": [{"id": "fb-001", "text": "Acaranya seru."}]},
        headers=HEADERS,
    )

    for resp in (single, batch):
        assert resp.status_code == 503
        assert resp.json()["error"]["code"] == "MODEL_NOT_READY"
