from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import MAX_CHAT_MESSAGE_LENGTH, clean_text
from app.schemas.intent import Intent


class Channel(StrEnum):
    """Where the participant sent the message from."""

    WEB = "web"
    TELEGRAM = "telegram"


class ChatRoute(StrEnum):
    """How /chat answered."""

    EVENT_CONTEXT = "event_context"
    TEMPLATE = "template"
    RAG = "rag"
    ESCALATE = "escalate"
    OUT_OF_SCOPE = "out_of_scope"
    CLARIFICATION = "clarification"


_EVENT_ID_DESCRIPTION = "Event id."
_EVENT_TITLE_DESCRIPTION = "Event title."
_SCHEDULED_AT_DESCRIPTION = "Event start, ISO 8601 UTC; replies show it in WIB."
_LOCATION_NAME_DESCRIPTION = "Venue name."
_REGISTRATION_URL_DESCRIPTION = "Public registration page."


class EventContextItem(BaseModel):
    """One event, same shape as current_event."""

    id: str = Field(..., description=_EVENT_ID_DESCRIPTION)
    title: str = Field(..., description=_EVENT_TITLE_DESCRIPTION)
    theme: str | None = Field(default=None, description="Event theme.")
    scheduled_at: str | None = Field(
        default=None, description=_SCHEDULED_AT_DESCRIPTION
    )
    location_type: str | None = Field(
        default=None, description="'javara_store_kemang' or 'partner_location'."
    )
    location_name: str | None = Field(
        default=None, description=_LOCATION_NAME_DESCRIPTION
    )
    collaborator: str | None = Field(
        default=None, description="Partner or speaker, if any."
    )
    status: str | None = Field(
        default=None, description="Event status, e.g. 'published' or 'ongoing'."
    )
    registration_url: str | None = Field(
        default=None, description=_REGISTRATION_URL_DESCRIPTION
    )


class UpcomingEventItem(BaseModel):
    """Slim event shape for upcoming_events."""

    id: str = Field(..., description=_EVENT_ID_DESCRIPTION)
    title: str = Field(..., description=_EVENT_TITLE_DESCRIPTION)
    scheduled_at: str | None = Field(
        default=None, description=_SCHEDULED_AT_DESCRIPTION
    )
    location_name: str | None = Field(
        default=None, description=_LOCATION_NAME_DESCRIPTION
    )
    registration_url: str | None = Field(
        default=None, description=_REGISTRATION_URL_DESCRIPTION
    )


class EventContext(BaseModel):
    """Event data sent by the back-end so this service stays stateless."""

    current_event: EventContextItem | None = Field(
        default=None,
        description=(
            "Web: the event page the participant has open, null on the event "
            "list. Telegram: always null."
        ),
    )
    registered_events: list[EventContextItem] = Field(
        default_factory=list,
        max_length=5,
        description=(
            "Telegram only: published or ongoing events this account registered "
            "for, nearest first (max 5). Empty on web."
        ),
    )
    upcoming_events: list[UpcomingEventItem] = Field(
        default_factory=list,
        max_length=5,
        description="Published events still to come, nearest first (max 5).",
    )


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
        ..., description="Event context assembled by the back-end."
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
    reply: str = Field(
        ...,
        description=(
            "Plain-text answer (no Markdown/HTML, may contain newlines); event "
            "times in WIB."
        ),
    )
    intent: Intent = Field(
        ...,
        description=(
            "Intent used for routing: the top model intent, or `tanya_event` "
            "when the event guard redirected the message."
        ),
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Model score of `intent` (0-1)."
    )
    is_confident: bool = Field(
        ...,
        description=(
            "False when the model's top score is below its threshold "
            "(clarification). Follows the top score even when the event guard "
            "redirected the message, so it can be true with `confidence` below "
            "the threshold."
        ),
    )
    route: ChatRoute = Field(..., description="How the reply was produced.")
    model_used: str = Field(
        ...,
        description="'rule-based', 'template', or the SLM or Gemini model name.",
    )
    fallback_used: bool = Field(
        ...,
        description="True when the rag route fell back to a later step in its chain.",
    )
    escalate_to_admin: bool = Field(
        ...,
        description=(
            "True on the telegram channel for hubungi_admin: the back-end forwards "
            "the message to the admin group."
        ),
    )
    latency_ms: int = Field(
        ..., ge=0, description="Total processing time in this service."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "reply": (
                        "Event Workshop Fermentasi Pangan Nusantara dijadwalkan "
                        "Sabtu, 5 Desember 2026 pukul 10.00 WIB di Javara Store Kemang, "
                        "Jakarta Selatan. Daftar di "
                        "https://javara-events.web.app/events/evt_001."
                    ),
                    "intent": "tanya_event",
                    "confidence": 0.91,
                    "is_confident": True,
                    "route": "event_context",
                    "model_used": "rule-based",
                    "fallback_used": False,
                    "escalate_to_admin": False,
                    "latency_ms": 12,
                }
            ]
        }
    )
