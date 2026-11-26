"""Promotional content generation contracts."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import clean_text

AI_DRAFT_DISCLAIMER = "Draft AI — wajib ditinjau"

# Instagram caption limit
MAX_CAPTION_LENGTH = 2200

_EXAMPLE_EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "description": "Belajar membuat olahan fermentasi alami dari bahan lokal Indonesia.",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi & Komunitas Pangan Lokal",
    "target_participants": 30,
    "registration_url": "https://javara-events.web.app/events/evt_001",
}


class LocationType(str, Enum):
    JAVARA_STORE_KEMANG = "javara_store_kemang"
    PARTNER_LOCATION = "partner_location"


class PromoEvent(BaseModel):
    """Event fields shared by /generate-caption and /generate-image."""

    id: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=200)
    theme: str | None = Field(default=None, max_length=200)
    scheduled_at: datetime = Field(
        ..., description="Event start, ISO 8601 UTC (e.g. 2026-12-05T03:00:00Z)."
    )
    location_type: LocationType
    location_name: str = Field(..., min_length=1, max_length=200)
    collaborator: str | None = Field(default=None, max_length=300)

    @field_validator("title", "location_name", mode="before")
    @classmethod
    def _strip_required(cls, value: Any) -> Any:
        return clean_text(value)

    @field_validator("theme", "collaborator", mode="before")
    @classmethod
    def _strip_optional(cls, value: Any) -> Any:
        # Blank optional text is treated as missing, not as an error.
        if isinstance(value, str):
            return value.strip() or None
        return value


class CaptionEvent(PromoEvent):
    description: str | None = Field(default=None, max_length=3000)
    target_participants: int | None = Field(default=None, ge=1)
    registration_url: str | None = Field(default=None, max_length=500)

    @field_validator("description", "registration_url", mode="before")
    @classmethod
    def _strip_caption_optional(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip() or None
        return value


class GenerateCaptionRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "examples": [
                {"event": _EXAMPLE_EVENT, "is_regenerate": False, "attempt": 1}
            ]
        }
    }

    event: CaptionEvent
    is_regenerate: bool = Field(
        default=False,
        description="True when the event already has a draft; the caption must differ.",
    )
    attempt: int = Field(
        default=1, ge=1, description="Draft number for this event, counted by the BE."
    )


class GenerateCaptionResponse(BaseModel):
    caption: str = Field(..., max_length=MAX_CAPTION_LENGTH)
    model_used: str = Field(
        ..., description="Gemini model name, or 'template' for the fallback caption."
    )
    fallback_used: bool
    disclaimer: str = AI_DRAFT_DISCLAIMER
    latency_ms: int = Field(..., ge=0)
