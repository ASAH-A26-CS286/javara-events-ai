from app.core.config import APP_VERSION


def test_health_returns_ok_and_version(client):
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == APP_VERSION


def test_health_is_public(client):
    response = client.get("/health", headers={})

    assert response.status_code == 200


def test_health_revision_defaults_to_local(client, monkeypatch):
    monkeypatch.delenv("K_REVISION", raising=False)

    assert client.get("/health").json()["revision"] == "local"


def test_health_reports_cloud_run_revision(client, monkeypatch):
    monkeypatch.setenv("K_REVISION", "javara-events-ai-00042-abc")

    assert client.get("/health").json()["revision"] == "javara-events-ai-00042-abc"


def test_health_commit_defaults_to_local(client, monkeypatch):
    monkeypatch.delenv("GIT_SHA", raising=False)

    assert client.get("/health").json()["commit"] == "local"


def test_health_reports_deployed_commit(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "8c81580")

    assert client.get("/health").json()["commit"] == "8c81580"


def test_health_echoes_request_id(client):
    response = client.get("/health", headers={"X-Request-ID": "tes-123"})

    assert response.headers["X-Request-ID"] == "tes-123"


def test_health_generates_request_id_when_missing(client):
    response = client.get("/health")

    assert response.headers.get("X-Request-ID")
