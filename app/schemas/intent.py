from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import TextRequest


class Intent(str, Enum):
    """What the participant wants. Names follow WBS v3.2 task 6.2.1."""

    TANYA_EVENT = "tanya_event"
    CARA_DAFTAR = "cara_daftar"
    INFO_JAVARA = "info_javara"
    HUBUNGI_ADMIN = "hubungi_admin"
    DI_LUAR_KONTEKS = "di_luar_konteks"


class PredictIntentRequest(TextRequest):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"text": "Kapan event masak bareng chef?"}]}
    )


class PredictIntentResponse(BaseModel):
    intent: Intent
    confidence: float = Field(..., ge=0.0, le=1.0)
