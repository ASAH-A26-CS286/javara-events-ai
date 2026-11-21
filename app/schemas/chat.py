from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import TextRequest
from app.schemas.intent import Intent


class Channel(str, Enum):
    WEB = "web"
    TELEGRAM = "telegram"


class ChatAction(str, Enum):
    ANSWER = "answer"
    CLARIFY = "clarify"
    FORWARD_TO_ADMIN = "forward_to_admin"
    REDIRECT_TO_TELEGRAM = "redirect_to_telegram"
    DECLINE = "decline"


class EventContext(BaseModel):
    """Event data sent by the back-end so info_event answers match stored data."""

    event_id: str | None = None
    title: str | None = None
    date: str | None = None
    location: str | None = None
    collaborator: str | None = None


class ChatRequest(TextRequest):
    channel: Channel = Field(..., description="Where the message came from.")
    event_context: EventContext | None = Field(
        default=None,
        description="Event the participant is asking about, if any.",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "text": "Kapan event masak bareng chef?",
                    "channel": "web",
                    "event_context": {
                        "event_id": "evt_001",
                        "title": "Masak Bareng Chef Andri",
                        "date": "2026-12-05",
                        "location": "Javara Store Kemang",
                    },
                }
            ]
        }
    )


class ChatResponse(BaseModel):
    intent: Intent
    confidence: float = Field(..., ge=0.0, le=1.0)
    reply: str
    action: ChatAction
