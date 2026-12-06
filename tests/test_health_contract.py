from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def test_health_matches_contract_shape(client):
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["service"] == "javara-events-ai"
    assert set(body["models_loaded"]) == {"intent", "sentiment", "rag_index"}
    assert body["timestamp"].endswith("Z")


def test_health_reports_intent_loaded_by_default(client):
    body = client.get("/health").json()

    assert body["models_loaded"] == {
        "intent": True,
        "sentiment": False,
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
            "sentiment": False,
            "rag_index": False,
        }
    finally:
        get_settings.cache_clear()
