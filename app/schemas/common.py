from pydantic import BaseModel, Field, field_validator

MAX_TEXT_LENGTH = 2000


class TextRequest(BaseModel):
    """Base request carrying one participant-written text."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_TEXT_LENGTH,
        description="Participant message or feedback text.",
    )

    @field_validator("text", mode="after")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("text must not be empty")
        return text
