import csv
import json
import os
from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

from app.core.config import get_settings
from app.main import create_app

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py
MODEL_DIR = (
    Path(__file__).resolve().parents[1] / "models" / "intent" / "tfidf-logreg-v1"
)
SNAPSHOT_TEST_CSV_ENV = "INTENT_TEST_CSV"
# The javara-events-data CSVs still use the dataset's original names for two
# classes; the model and API use the canonical Intent values.
DATASET_LABEL_ALIASES = {
    "info_event": "tanya_event",
    "out_of_context": "di_luar_konteks",
}

ALL_INTENTS = {
    "tanya_event",
    "cara_daftar",
    "info_javara",
    "hubungi_admin",
    "di_luar_konteks",
}

INTENT_CASES = [
    ("Kapan event masak bareng chef?", "tanya_event"),
    ("Jadwal workshop teh Javara bulan ini tanggal berapa?", "tanya_event"),
    ("Di ruangan mana kelas fermentasi diadakan?", "tanya_event"),
    ("daftarnya gimana min?", "cara_daftar"),
    ("Cara isi formulir RSVP event di web bagaimana?", "cara_daftar"),
    ("Kalau mau batalin pendaftaran workshop gimana?", "cara_daftar"),
    ("Javara jual apa aja sih?", "info_javara"),
    ("Alamat lengkap flagship store Javara Kemang di mana?", "info_javara"),
    ("Filosofi Javara Culture itu maksudnya apa?", "info_javara"),
    ("Boleh ngomong sama orangnya?", "hubungi_admin"),
    ("Form pendaftaran error terus gak bisa disubmit, tolong bantu.", "hubungi_admin"),
    ("Minta nomor WhatsApp customer service admin Javara dong.", "hubungi_admin"),
    ("Siapa presiden Indonesia?", "di_luar_konteks"),
    ("Berapa hasil skor bola Liga Champions tadi malam?", "di_luar_konteks"),
    ("Cara merawat kucing anggora biar gak rontok bulunya?", "di_luar_konteks"),
]


@pytest.mark.parametrize("text,expected", INTENT_CASES)
def test_predict_intent_routes_real_model_across_all_intents(client, text, expected):
    response = client.post(
        "/predict-intent",
        json={"text": text},
        headers={**HEADERS, "X-Request-ID": "req-intent-1"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.headers["X-Request-ID"] == "req-intent-1"

    body = response.json()
    assert body["intent"] == expected
    assert 0.0 <= body["confidence"] <= 1.0
    assert body["threshold"] == pytest.approx(0.30)
    assert body["is_confident"] is (body["confidence"] >= body["threshold"])
    assert body["model_used"] == "tfidf-logreg-v1"
    assert set(body["scores"]) == ALL_INTENTS
    assert all(0.0 <= v <= 1.0 for v in body["scores"].values())
    assert sum(body["scores"].values()) == pytest.approx(1.0, abs=1e-5)
    assert body["scores"][expected] == pytest.approx(body["confidence"])


def test_predict_intent_low_confidence_on_out_of_vocab_noise(client):
    response = client.post(
        "/predict-intent",
        json={"text": "zzzzqqqqxxxx yyyynnnnkkkk"},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["confidence"] < body["threshold"]
    assert body["is_confident"] is False


def test_predict_intent_rejects_empty_text(client):
    response = client.post("/predict-intent", json={"text": "   "}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_predict_intent_rejects_missing_text(client):
    response = client.post("/predict-intent", json={}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_predict_intent_rejects_too_long_text(client):
    response = client.post("/predict-intent", json={"text": "x" * 501}, headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_predict_intent_accepts_500_chars(client):
    response = client.post("/predict-intent", json={"text": "x" * 500}, headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["is_confident"] is False
    assert body["model_used"] == "tfidf-logreg-v1"


def test_predict_intent_requires_api_key(client):
    response = client.post("/predict-intent", json={"text": "halo"})

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_predict_intent_rejects_wrong_api_key(client):
    response = client.post(
        "/predict-intent",
        json={"text": "halo"},
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_predict_intent_returns_503_when_model_not_ready(monkeypatch):
    monkeypatch.setenv("INTENT_MODEL_DIR", "/nonexistent/intent-model")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as local_client:
            health_resp = local_client.get("/health")
            assert health_resp.status_code == status.HTTP_200_OK
            assert health_resp.json()["models_loaded"]["intent"] is False

            resp = local_client.post(
                "/predict-intent",
                json={"text": "Kapan event masak bareng?"},
                headers=HEADERS,
            )
            assert resp.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
            body = resp.json()
            assert body["success"] is False
            assert body["error"]["code"] == "MODEL_NOT_READY"
    finally:
        get_settings.cache_clear()


def test_predict_intent_returns_500_without_leaking_traceback(client, monkeypatch):
    classifier = client.app.state.intent_classifier

    def _boom(_text: str):
        raise RuntimeError("SECRET_INTERNAL_TRACEBACK_TOKEN")

    monkeypatch.setattr(classifier, "predict", _boom)

    resp = client.post(
        "/predict-intent",
        json={"text": "Kapan event terdekat?"},
        headers=HEADERS,
    )

    assert resp.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert body["error"]["message"] == "Internal server error"
    assert "SECRET_INTERNAL_TRACEBACK_TOKEN" not in resp.text


def test_predict_intent_logs_metadata_without_raw_user_text(client, caplog):
    sentinel_text = "UNIQUE_RAW_USER_MESSAGE_NEVER_LOG_ME_98765"
    with caplog.at_level("INFO"):
        resp = client.post(
            "/predict-intent",
            json={"text": f"Kapan jadwal event Javara {sentinel_text}?"},
            headers=HEADERS,
        )

    assert resp.status_code == status.HTTP_200_OK
    assert sentinel_text not in caplog.text
    intent_records = [r for r in caplog.records if r.message == "Intent classified"]
    assert intent_records
    rec = intent_records[-1]
    assert rec.model_version == "tfidf-logreg-v1"
    assert rec.status == "success"
    assert hasattr(rec, "latency_ms")


def test_training_serving_parity_across_representative_cases(client):
    # Always verify deterministic service parity across the 15 representative cases
    service = client.app.state.intent_classifier
    for text, expected in INTENT_CASES:
        api_body = client.post(
            "/predict-intent", json={"text": text}, headers=HEADERS
        ).json()
        svc_resp = service.predict(text)
        assert api_body["intent"] == svc_resp.intent.value == expected
        assert api_body["scores"] == pytest.approx(svc_resp.scores, abs=1e-7)


def test_heldout_150_sample_parity_when_intent_test_csv_provided(client):
    snapshot_value = os.environ.get(SNAPSHOT_TEST_CSV_ENV)
    if not snapshot_value:
        pytest.skip(
            "Set INTENT_TEST_CSV to the held-out intent_test.csv path to run "
            "the 150-sample parity check."
        )

    snapshot_csv = Path(snapshot_value)
    assert snapshot_csv.is_file(), (
        f"{SNAPSHOT_TEST_CSV_ENV} points to a missing file: {snapshot_csv}"
    )

    metadata = json.loads((MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))
    y_true: list[str] = []
    y_pred: list[str] = []
    with snapshot_csv.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            resp = client.post(
                "/predict-intent",
                json={"text": row["text"]},
                headers=HEADERS,
            )
            assert resp.status_code == status.HTTP_200_OK
            body = resp.json()
            y_true.append(DATASET_LABEL_ALIASES.get(row["intent"], row["intent"]))
            y_pred.append(body["intent"])

    assert len(y_true) == 150
    acc = accuracy_score(y_true, y_pred)
    macro_f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    assert acc == pytest.approx(metadata["metrics"]["test_accuracy"], abs=1e-6)
    assert macro_f1 == pytest.approx(metadata["metrics"]["test_f1_macro"], abs=1e-6)
    recorded = metadata["metrics"]["confusion_matrix"]
    assert recorded["labels"] == metadata["label_order"]
    matrix = confusion_matrix(y_true, y_pred, labels=recorded["labels"])
    assert matrix.tolist() == recorded["matrix"]
