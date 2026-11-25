from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MAX_INTENT_TEXT_LENGTH, TextRequest


class Intent(str, Enum):
    """What the participant wants. Names follow WBS v3.2 task 6.2.1."""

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
    intent: Intent
    confidence: float = Field(..., ge=0.0, le=1.0)
    is_confident: bool
    threshold: float = Field(..., ge=0.0, le=1.0)
    model_used: str
    scores: dict[str, float]
