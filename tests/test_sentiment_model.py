"""Sentiment model bundle, loader checks, and FastAPI contract."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.ml.sentiment_classifier import (
    DEFAULT_SENTIMENT_MODEL_DIR,
    SentimentModelLoadError,
    load_sentiment_classifier,
    resolve_sentiment_model_dir,
)
from app.schemas.sentiment import Sentiment

HEADERS = {"X-API-Key": "test-internal-key"}


def test_sentiment_artifacts_load_and_verify() -> None:
    service = load_sentiment_classifier(DEFAULT_SENTIMENT_MODEL_DIR)
    assert service.model_used == "tfidf-logreg-sentiment-v2"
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
    assert body["model_used"] == "tfidf-logreg-sentiment-v2"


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
    assert body["model_used"] == "tfidf-logreg-sentiment-v2"
    assert [r["id"] for r in body["results"]] == ["fb-001", "fb-002"]
    for row in body["results"]:
        assert row["sentiment"] in {"positive", "negative"}
        assert 0.0 <= row["confidence"] <= 1.0


def test_predict_sentiment_model_not_ready(monkeypatch) -> None:
    monkeypatch.setenv("SENTIMENT_MODEL_DIR", "/nonexistent/sentiment-model")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as local_client:
            single = local_client.post(
                "/predict-sentiment", json={"text": "Acaranya seru."}, headers=HEADERS
            )
            batch = local_client.post(
                "/predict-sentiment/batch",
                json={"items": [{"id": "fb-001", "text": "Acaranya seru."}]},
                headers=HEADERS,
            )
    finally:
        get_settings.cache_clear()

    for resp in (single, batch):
        assert resp.status_code == 503
        body = resp.json()
        assert body["error"]["code"] == "MODEL_NOT_READY"
        assert body["error"]["message"] == (
            "Sentiment classification model is not loaded"
        )


def test_predict_sentiment_returns_500_without_leaking_error(client, monkeypatch):
    classifier = client.app.state.sentiment_classifier

    def _boom(*_args):
        raise RuntimeError("SECRET_INTERNAL_TRACEBACK_TOKEN")

    monkeypatch.setattr(classifier, "predict", _boom)
    monkeypatch.setattr(classifier, "predict_batch", _boom)

    single = client.post(
        "/predict-sentiment", json={"text": "Acaranya seru."}, headers=HEADERS
    )
    batch = client.post(
        "/predict-sentiment/batch",
        json={"items": [{"id": "fb-001", "text": "Acaranya seru."}]},
        headers=HEADERS,
    )

    for resp in (single, batch):
        assert resp.status_code == 500
        assert resp.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "SECRET_INTERNAL_TRACEBACK_TOKEN" not in resp.text


def _copy_bundle(tmp_path: Path) -> Path:
    bundle = tmp_path / "bundle"
    shutil.copytree(resolve_sentiment_model_dir(DEFAULT_SENTIMENT_MODEL_DIR), bundle)
    return bundle


def _rewrite_checksums(bundle: Path) -> None:
    lines = [
        f"{hashlib.sha256((bundle / name).read_bytes()).hexdigest()}  {name}"
        for name in ("model.joblib", "labels.json", "metadata.json")
    ]
    (bundle / "checksum.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("metadata.json", '{"model_name": '),
        ("metadata.json", "[]"),
        ("labels.json", '"negative"'),
        ("model.joblib", "not a pickle"),
    ],
)
def test_corrupt_bundle_raises_load_error(tmp_path, filename, content) -> None:
    # Checksums are rewritten, so only the content checks can catch these.
    bundle = _copy_bundle(tmp_path)
    (bundle / filename).write_text(content, encoding="utf-8")
    _rewrite_checksums(bundle)

    with pytest.raises(SentimentModelLoadError):
        load_sentiment_classifier(bundle)


@pytest.mark.parametrize("threshold", ["high", 0, 1.5])
def test_invalid_threshold_raises_load_error(tmp_path, threshold) -> None:
    bundle = _copy_bundle(tmp_path)
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    meta["threshold"] = threshold
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rewrite_checksums(bundle)

    with pytest.raises(SentimentModelLoadError):
        load_sentiment_classifier(bundle)


def test_checksum_mismatch_raises_load_error(tmp_path) -> None:
    bundle = _copy_bundle(tmp_path)
    (bundle / "labels.json").write_text('["positive", "negative"]', encoding="utf-8")

    with pytest.raises(SentimentModelLoadError):
        load_sentiment_classifier(bundle)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Makanannya enak", Sentiment.POSITIVE),
        ("Makanannya tidak enak", Sentiment.NEGATIVE),
        ("Acaranya membosankan", Sentiment.NEGATIVE),
        ("Acaranya tidak membosankan", Sentiment.POSITIVE),
    ],
)
def test_negation_flips_the_label(text: str, expected: Sentiment) -> None:
    service = load_sentiment_classifier(DEFAULT_SENTIMENT_MODEL_DIR)
    assert service.predict(text).sentiment is expected


def test_previous_bundle_still_loads_with_its_own_preprocessing() -> None:
    # Rolling back is a SENTIMENT_MODEL_DIR change only, so v1 must keep giving
    # the answers it gave when it was the default.
    service = load_sentiment_classifier("models/sentiment/tfidf-logreg-sentiment-v1")
    assert service.model_used == "tfidf-logreg-sentiment-v1"
    assert service.preprocessing_version == "v1.0.0"
    assert service.predict("tidak mengecewakan").confidence == pytest.approx(
        0.7298, abs=1e-4
    )


def test_unknown_preprocessing_version_raises_load_error(tmp_path) -> None:
    bundle = _copy_bundle(tmp_path)
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    meta["preprocessing_version"] = "sentiment-v9.9.9"
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rewrite_checksums(bundle)

    with pytest.raises(SentimentModelLoadError, match="sentiment-v9.9.9"):
        load_sentiment_classifier(bundle)
