from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def test_health_matches_contract_shape(client):
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["service"] == "javara-events-ai"
    assert set(body["models_loaded"]) == {"intent", "sentiment", "rag_index"}
    assert body["timestamp"].endswith("Z")


def test_health_reports_models_loaded_by_default(client):
    body = client.get("/health").json()

    assert body["models_loaded"] == {
        "intent": True,
        "sentiment": True,
        "rag_index": False,
    }


def test_health_reports_intent_false_when_model_dir_missing(monkeypatch):
    monkeypatch.setenv("INTENT_MODEL_DIR", "/nonexistent/intent-model")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as test_client:
            body = test_client.get("/health").json()
        assert body["models_loaded"] == {
            "intent": False,
            "sentiment": True,
            "rag_index": False,
        }
    finally:
        get_settings.cache_clear()


def test_unexpected_intent_load_error_keeps_service_up(monkeypatch):
    import app.main as main_module

    def _broken_loader(_model_dir):
        raise TypeError("'int' object is not iterable")

    monkeypatch.setattr(main_module, "load_intent_classifier", _broken_loader)
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as test_client:
            body = test_client.get("/health").json()
            intent_resp = test_client.post(
                "/predict-intent",
                json={"text": "Kapan event masak bareng?"},
                headers={"X-API-Key": "test-internal-key"},
            )
    finally:
        get_settings.cache_clear()

    assert body["status"] == "ok"
    assert body["models_loaded"]["intent"] is False
    assert intent_resp.status_code == 503
    assert intent_resp.json()["error"]["code"] == "MODEL_NOT_READY"


def test_health_reports_sentiment_false_when_model_dir_missing(monkeypatch):
    monkeypatch.setenv("SENTIMENT_MODEL_DIR", "/nonexistent/sentiment-model")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as test_client:
            body = test_client.get("/health").json()
    finally:
        get_settings.cache_clear()

    assert body["models_loaded"] == {
        "intent": True,
        "sentiment": False,
        "rag_index": False,
    }


def test_unexpected_sentiment_load_error_keeps_service_up(monkeypatch):
    import app.main as main_module

    def _broken_loader(_model_dir):
        raise TypeError("unexpected")

    monkeypatch.setattr(main_module, "load_sentiment_classifier", _broken_loader)
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as test_client:
            body = test_client.get("/health").json()
            resp = test_client.post(
                "/predict-sentiment",
                json={"text": "Acaranya seru."},
                headers={"X-API-Key": "test-internal-key"},
            )
    finally:
        get_settings.cache_clear()

    assert body["status"] == "ok"
    assert body["models_loaded"]["sentiment"] is False
    assert body["models_loaded"]["intent"] is True
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "MODEL_NOT_READY"
