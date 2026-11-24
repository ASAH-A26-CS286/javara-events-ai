from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MAX_SENTIMENT_TEXT_LENGTH, TextRequest

# Informative label from the contract (§2.3); the back-end owns the UI label.
SENTIMENT_LABEL = "Hasil klasifikasi model AI"


class Sentiment(str, Enum):
    POSITIF = "positif"
    NEGATIF = "negatif"


class PredictSentimentRequest(TextRequest):
    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_SENTIMENT_TEXT_LENGTH,
        description="Participant feedback text (1-1000 characters after trimming).",
    )
    event_id: str | None = Field(
        default=None,
        description="Optional, log-only; does not affect classification.",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"text": "Acaranya seru banget!", "event_id": "evt_001"}]
        }
    )


class PredictSentimentResponse(BaseModel):
    sentiment: Sentiment
    confidence: float = Field(..., ge=0.0, le=1.0)
    model_used: str
    label: str


class SentimentBatchItem(TextRequest):
    """One feedback item for the batch endpoint (seed backfill, §2.3)."""

    id: str = Field(..., min_length=1, description="Feedback id, echoed in results.")
    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_SENTIMENT_TEXT_LENGTH,
    )


class SentimentBatchRequest(BaseModel):
    items: list[SentimentBatchItem] = Field(..., min_length=1, max_length=100)


class SentimentBatchItemResult(BaseModel):
    id: str
    sentiment: Sentiment
    confidence: float = Field(..., ge=0.0, le=1.0)


class SentimentBatchResponse(BaseModel):
    results: list[SentimentBatchItemResult]
    model_used: str
