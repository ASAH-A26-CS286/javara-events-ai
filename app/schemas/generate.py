"""Promotional content generation contracts."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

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


class ImageRatio(str, Enum):
    PORTRAIT_4_5 = "4:5"  # Instagram feed
    STORY_9_16 = "9:16"  # Instagram story / reels


# Final canvas per ratio after text is composited. The back-end rejects an
# image whose dimensions differ, so these must match layout_spec_v2.json.
IMAGE_SIZES: dict[ImageRatio, tuple[int, int]] = {
    ImageRatio.PORTRAIT_4_5: (1080, 1350),
    ImageRatio.STORY_9_16: (1080, 1920),
}
IMAGE_MIME_TYPE = "image/png"
# Per image, after base64 decode. Decimal MB so it is safe whichever way the
# back-end counts.
MAX_IMAGE_BYTES = 5_000_000
DEFAULT_BACKGROUND_MODEL = "default-background"
IMAGE_PIPELINE_FAILED = "IMAGE_PIPELINE_FAILED"


class GenerateImageRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "event": {
                        k: v
                        for k, v in _EXAMPLE_EVENT.items()
                        if k in PromoEvent.model_fields
                    },
                    "ratios": ["4:5", "9:16"],
                    "is_regenerate": False,
                }
            ]
        }
    }

    event: PromoEvent
    ratios: list[ImageRatio] = Field(
        ...,
        min_length=1,
        max_length=len(ImageRatio),
        description=(
            "Unique subset of 4:5 and 9:16. One ratio is sent when retrying a "
            "failed image. Response images follow this order."
        ),
    )
    is_regenerate: bool = Field(
        default=False,
        description="True when the event already has a draft; the image must differ.",
    )

    @field_validator("ratios")
    @classmethod
    def _unique_ratios(cls, value: list[ImageRatio]) -> list[ImageRatio]:
        if len(set(value)) != len(value):
            raise ValueError("ratios must not contain duplicates")
        return value


class ImageStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class ImageError(BaseModel):
    code: Literal["IMAGE_PIPELINE_FAILED"] = IMAGE_PIPELINE_FAILED
    message: str


class ImageResult(BaseModel):
    """One ratio's outcome. Each ratio runs its own fallback chain, so
    model_used and fallback_used are reported per image.

    success: every image field is set and error is null.
    failed (the whole chain, default background included, failed): image
    fields and model_used are null and error is set.
    """

    ratio: ImageRatio
    status: ImageStatus
    mime_type: Literal["image/png"] | None
    width: int | None
    height: int | None
    image_base64: str | None
    model_used: str | None = Field(
        ..., description="Gemini image model name, or 'default-background'."
    )
    fallback_used: bool
    error: ImageError | None

    @model_validator(mode="after")
    def _consistent_with_status(self) -> Self:
        image_fields = (
            self.mime_type,
            self.width,
            self.height,
            self.image_base64,
            self.model_used,
        )
        if self.status is ImageStatus.SUCCESS:
            if any(v is None for v in image_fields) or self.error is not None:
                raise ValueError("success needs every image field set and no error")
            if (self.width, self.height) != IMAGE_SIZES[self.ratio]:
                raise ValueError(
                    f"{self.ratio.value} must be {IMAGE_SIZES[self.ratio]}, "
                    f"got {(self.width, self.height)}"
                )
        elif any(v is not None for v in image_fields) or self.error is None:
            raise ValueError("failed needs null image fields and an error")
        return self

    @classmethod
    def success(
        cls, ratio: ImageRatio, image_base64: str, model_used: str, fallback_used: bool
    ) -> Self:
        width, height = IMAGE_SIZES[ratio]
        return cls(
            ratio=ratio,
            status=ImageStatus.SUCCESS,
            mime_type=IMAGE_MIME_TYPE,
            width=width,
            height=height,
            image_base64=image_base64,
            model_used=model_used,
            fallback_used=fallback_used,
            error=None,
        )

    @classmethod
    def failed(cls, ratio: ImageRatio, message: str) -> Self:
        # Reached only after every step, default background included, was tried.
        return cls(
            ratio=ratio,
            status=ImageStatus.FAILED,
            mime_type=None,
            width=None,
            height=None,
            image_base64=None,
            model_used=None,
            fallback_used=True,
            error=ImageError(message=message),
        )


class GenerateImageResponse(BaseModel):
    images: list[ImageResult] = Field(..., min_length=1)
    disclaimer: str = AI_DRAFT_DISCLAIMER
    latency_ms: int = Field(..., ge=0)
