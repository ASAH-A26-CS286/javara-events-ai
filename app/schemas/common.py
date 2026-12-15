from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

MAX_INTENT_TEXT_LENGTH = 500
MAX_CHAT_MESSAGE_LENGTH = 500
MAX_SENTIMENT_TEXT_LENGTH = 1000


def clean_text(value: Any) -> Any:
    """Trim participant-written text; reject blank input.

    Runs before length validation so the contract's character limits
    apply to the trimmed text.
    """
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
    return value


class TextRequest(BaseModel):
    """Base request carrying one participant-written text.

    Subclasses set their own max_length: 500 for intent, 1000 for
    sentiment (API contract).
    """

    text: str = Field(
        ...,
        min_length=1,
        description="Participant message or feedback text.",
    )

    @field_validator("text", mode="before")
    @classmethod
    def _strip_text(cls, value: Any) -> Any:
        return clean_text(value)


# Error envelope. Documents what app.core.errors.error_body() returns, so
# /docs shows the real error shape instead of FastAPI's default 422 body.


class ErrorDetail(BaseModel):
    """One invalid field in a validation error."""

    field: str = Field(..., description="Dotted path of the invalid field.")
    reason: str = Field(..., description="Why the value was rejected.")


class ErrorInfo(BaseModel):
    """What went wrong."""

    code: str = Field(
        ...,
        description=(
            "Machine-readable code: UNAUTHORIZED, VALIDATION_ERROR, "
            "MODEL_NOT_READY, INTERNAL_SERVER_ERROR."
        ),
    )
    message: str = Field(..., description="Human-readable summary.")
    details: list[ErrorDetail] = Field(
        default_factory=list,
        description="One item per invalid field (VALIDATION_ERROR only).",
    )


class ErrorMeta(BaseModel):
    """Response metadata."""

    timestamp: str = Field(..., description="ISO 8601 UTC with milliseconds.")


class ErrorResponse(BaseModel):
    """Error envelope used by every error response of this service."""

    success: Literal[False] = Field(default=False, description="Always false.")
    error: ErrorInfo = Field(..., description="Error code, message, and details.")
    meta: ErrorMeta = Field(..., description="Response metadata.")


_ERROR_EXAMPLES: dict[int, tuple[str, str, str, list[dict[str, str]]]] = {
    401: (
        "Missing or invalid `X-API-Key` header.",
        "UNAUTHORIZED",
        "Missing or invalid API key",
        [],
    ),
    422: (
        "Request body failed validation.",
        "VALIDATION_ERROR",
        "Request validation failed",
        [{"field": "text", "reason": "Field required"}],
    ),
    500: (
        "Unexpected server error.",
        "INTERNAL_SERVER_ERROR",
        "Internal server error",
        [],
    ),
    503: (
        "The model this endpoint needs failed to load at startup.",
        "MODEL_NOT_READY",
        "Intent classification model is not loaded",
        [],
    ),
}


def error_responses(*statuses: int, **overrides: str) -> dict[int | str, Any]:
    """OpenAPI `responses` entries for the given error statuses.

    Per status, the description can be overridden with `status_<code>="..."`
    and the example `error.message` with `message_<code>="..."`, e.g.
    `message_503="Sentiment classification model is not loaded"`.
    """
    responses: dict[int | str, Any] = {}
    for status_code in statuses:
        description, code, message, details = _ERROR_EXAMPLES[status_code]
        message = overrides.get(f"message_{status_code}", message)
        responses[status_code] = {
            "model": ErrorResponse,
            "description": overrides.get(f"status_{status_code}", description),
            "content": {
                "application/json": {
                    "example": {
                        "success": False,
                        "error": {
                            "code": code,
                            "message": message,
                            "details": details,
                        },
                        "meta": {"timestamp": "2026-12-01T03:00:00.000Z"},
                    }
                }
            },
        }
    return responses
