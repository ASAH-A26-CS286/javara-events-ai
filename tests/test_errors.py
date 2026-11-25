from fastapi import status

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py


def test_validation_error_uses_standard_envelope(client):
    response = client.post("/predict-intent", json={"text": "   "}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"]
    assert body["error"]["details"][0]["field"] == "text"
    assert body["error"]["details"][0]["reason"]
    assert body["meta"]["timestamp"].endswith("Z")


def test_unauthorized_uses_standard_envelope(client):
    response = client.post("/predict-intent", json={"text": "halo"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert "API key" in body["error"]["message"]


def test_not_found_uses_standard_envelope(client):
    response = client.get("/tidak-ada")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"


def test_not_implemented_uses_standard_envelope(client):
    response = client.post("/generate-caption", json={}, headers=HEADERS)

    assert response.status_code == status.HTTP_501_NOT_IMPLEMENTED
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_IMPLEMENTED"


def test_error_response_echoes_request_id(client):
    response = client.post(
        "/predict-intent",
        json={"text": "halo"},
        headers={"X-Request-ID": "err-1"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers["X-Request-ID"] == "err-1"
