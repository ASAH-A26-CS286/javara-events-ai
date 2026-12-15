"""The /docs schema must describe what the service really returns."""

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import error_body
from app.main import create_app
from app.schemas.chat import ChatResponse
from app.schemas.common import ErrorResponse
from app.schemas.generate import GenerateCaptionResponse, GenerateImageResponse
from app.schemas.health import HealthResponse
from app.schemas.intent import PredictIntentResponse
from app.schemas.sentiment import (
    PredictSentimentResponse,
    SentimentBatchRequest,
    SentimentBatchResponse,
)

PROTECTED_PATHS = [
    "/predict-intent",
    "/predict-sentiment",
    "/predict-sentiment/batch",
    "/generate-caption",
    "/generate-image",
    "/chat",
]


@pytest.fixture
def openapi(client):
    return client.get("/openapi.json").json()


def test_docs_and_schema_are_off_in_production(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as c:
            for path in ("/docs", "/redoc", "/openapi.json"):
                assert c.get(path).status_code == 404, path
    finally:
        get_settings.cache_clear()


def test_only_swagger_ui_is_served_locally(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 404


@pytest.mark.parametrize("path", PROTECTED_PATHS)
def test_protected_endpoints_document_error_envelope(openapi, path):
    responses = openapi["paths"][path]["post"]["responses"]
    for status_code in ("401", "422", "500"):
        schema = responses[status_code]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorResponse"}, status_code


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("/predict-intent", "Intent classification model is not loaded"),
        ("/chat", "Intent classification model is not loaded"),
        ("/predict-sentiment", "Sentiment classification model is not loaded"),
        ("/predict-sentiment/batch", "Sentiment classification model is not loaded"),
    ],
)
def test_model_endpoints_document_model_not_ready(openapi, path, message):
    response = openapi["paths"][path]["post"]["responses"]["503"]
    content = response["content"]["application/json"]
    assert content["schema"] == {"$ref": "#/components/schemas/ErrorResponse"}
    assert content["example"]["error"]["code"] == "MODEL_NOT_READY"
    # The documented message is the one the endpoint really returns.
    assert content["example"]["error"]["message"] == message


def test_fastapi_default_validation_schema_is_not_documented(openapi):
    assert "HTTPValidationError" not in openapi["components"]["schemas"]


def test_every_operation_has_a_description(openapi):
    for path, operations in openapi["paths"].items():
        for method, operation in operations.items():
            assert operation.get("description"), f"{method.upper()} {path}"


def test_every_schema_field_has_a_description(openapi):
    missing = [
        f"{name}.{field}"
        for name, schema in openapi["components"]["schemas"].items()
        for field, prop in schema.get("properties", {}).items()
        # Nested-model fields are $ref'd; the referenced schema is documented.
        if "description" not in prop and "$ref" not in prop
    ]
    assert missing == []


def test_error_body_matches_documented_envelope():
    body = error_body("VALIDATION_ERROR", "bad", [{"field": "x", "reason": "y"}])
    ErrorResponse.model_validate(body)


@pytest.mark.parametrize(
    "model",
    [
        HealthResponse,
        PredictIntentResponse,
        PredictSentimentResponse,
        SentimentBatchRequest,
        SentimentBatchResponse,
        ChatResponse,
        GenerateCaptionResponse,
        GenerateImageResponse,
    ],
)
def test_schema_examples_are_valid(model: type[BaseModel]):
    examples = model.model_json_schema()["examples"]
    assert examples
    for example in examples:
        model.model_validate(example)
