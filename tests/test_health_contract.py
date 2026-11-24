def test_health_matches_contract_shape(client):
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["service"] == "javara-events-ai"
    assert set(body["models_loaded"]) == {"intent", "sentiment", "rag_index"}
    assert body["timestamp"].endswith("Z")


def test_health_models_not_loaded_in_mock_mode(client):
    body = client.get("/health").json()

    assert body["models_loaded"] == {
        "intent": False,
        "sentiment": False,
        "rag_index": False,
    }
