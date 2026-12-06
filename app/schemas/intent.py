from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MAX_INTENT_TEXT_LENGTH, TextRequest


class Intent(StrEnum):
    """What the participant wants."""

    TANYA_EVENT = "tanya_event"
    CARA_DAFTAR = "cara_daftar"
    INFO_JAVARA = "info_javara"
    HUBUNGI_ADMIN = "hubungi_admin"
    DI_LUAR_KONTEKS = "di_luar_konteks"


class PredictIntentRequest(TextRequest):
    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_INTENT_TEXT_LENGTH,
        description="Participant message text (1-500 characters after trimming).",
    )

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"text": "Kapan event masak bareng chef?"}]}
    )


class PredictIntentResponse(BaseModel):
    intent: Intent = Field(..., description="Intent with the highest score.")
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Score of the predicted intent (0-1)."
    )
    is_confident: bool = Field(
        ...,
        description=(
            "True when confidence >= threshold; /chat asks for clarification otherwise."
        ),
    )
    threshold: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence threshold in use."
    )
    model_used: str = Field(
        ..., description="Intent model name, or 'mock' while the mock is used."
    )
    scores: dict[str, float] = Field(
        ..., description="Score per intent, keyed by intent value; sums to 1."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "intent": "tanya_event",
                    "confidence": 0.91,
                    "is_confident": True,
                    "threshold": 0.6,
                    "model_used": "tfidf-linear-svm-v1",
                    "scores": {
                        "tanya_event": 0.91,
                        "cara_daftar": 0.04,
                        "info_javara": 0.03,
                        "hubungi_admin": 0.01,
                        "di_luar_konteks": 0.01,
                    },
                }
            ]
        }
    )
