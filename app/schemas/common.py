from typing import Any

from pydantic import BaseModel, Field, field_validator

MAX_INTENT_TEXT_LENGTH = 500
MAX_CHAT_MESSAGE_LENGTH = 500
MAX_SENTIMENT_TEXT_LENGTH = 1000


def clean_text(value: Any) -> Any:
    """Trim participant-written text; reject blank input.

    Runs before length validation so the contract's character limits
    apply to the trimmed text (API contract §2.2-§2.3, §2.6).
    """
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
    return value


class TextRequest(BaseModel):
    """Base request carrying one participant-written text.

    Subclasses set their own max_length: 500 for intent, 1000 for
    sentiment (API contract §2.2-§2.3).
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
