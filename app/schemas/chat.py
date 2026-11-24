from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import MAX_CHAT_MESSAGE_LENGTH, clean_text
from app.schemas.intent import Intent


class Channel(str, Enum):
    WEB = "web"
    TELEGRAM = "telegram"


class ChatRoute(str, Enum):
    """How /chat answered (API contract §2.6)."""

    EVENT_CONTEXT = "event_context"
    TEMPLATE = "template"
    RAG = "rag"
    ESCALATE = "escalate"
    OUT_OF_SCOPE = "out_of_scope"
    CLARIFICATION = "clarification"


class EventContextItem(BaseModel):
    """One event, same shape as current_event (§2.6)."""

    id: str
    title: str
    theme: str | None = None
    scheduled_at: str | None = None
    location_type: str | None = None
    location_name: str | None = None
    collaborator: str | None = None
    status: str | None = None
    registration_url: str | None = None


class UpcomingEventItem(BaseModel):
    """Slim event shape for upcoming_events (§2.6)."""

    id: str
    title: str
    scheduled_at: str | None = None
    location_name: str | None = None
    registration_url: str | None = None


class EventContext(BaseModel):
    """Event data sent by the back-end so this service stays stateless (§2.0e)."""

    current_event: EventContextItem | None = None
    registered_events: list[EventContextItem] = Field(
        default_factory=list, max_length=5
    )
    upcoming_events: list[UpcomingEventItem] = Field(default_factory=list, max_length=5)


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=MAX_CHAT_MESSAGE_LENGTH,
        description="Participant message (1-500 characters after trimming).",
    )
    channel: Channel = Field(..., description="Where the message came from.")
    session_id: str = Field(
        ...,
        min_length=1,
        description="web_<uuid-v4> or tg_<telegram_chat_id>; log/correlation only.",
    )
    telegram_chat_id: int | None = Field(
        default=None, description="Set on the telegram channel, null on web."
    )
    event_context: EventContext = Field(
        ..., description="Event context assembled by the back-end (§2.6)."
    )

    @field_validator("message", mode="before")
    @classmethod
    def _strip_message(cls, value: Any) -> Any:
        return clean_text(value)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "Kapan event masak bareng chef?",
                    "channel": "web",
                    "session_id": "web_3f2b8c1e-7a4d-4e2b-9c11-5d0e6f7a8b9c",
                    "telegram_chat_id": None,
                    "event_context": {
                        "current_event": {
                            "id": "evt_001",
                            "title": "Workshop Fermentasi Pangan Nusantara",
                            "scheduled_at": "2026-12-05T03:00:00Z",
                            "location_name": "Javara Store Kemang, Jakarta Selatan",
                            "registration_url": "https://javara-events.web.app/events/evt_001",
                        },
                        "registered_events": [],
                        "upcoming_events": [],
                    },
                }
            ]
        }
    )


class ChatResponse(BaseModel):
    reply: str
    intent: Intent
    confidence: float = Field(..., ge=0.0, le=1.0)
    is_confident: bool
    route: ChatRoute
    model_used: str
    fallback_used: bool
    escalate_to_admin: bool
    latency_ms: int = Field(..., ge=0)
