from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MAX_SENTIMENT_TEXT_LENGTH, TextRequest


class Sentiment(StrEnum):
    """Sentiment label of a feedback text."""

    POSITIVE = "positive"
    NEGATIVE = "negative"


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


_SENTIMENT_DESCRIPTION = "Predicted sentiment."
_CONFIDENCE_DESCRIPTION = "Score of the predicted sentiment (0-1)."
_MODEL_USED_DESCRIPTION = "Name of the trained sentiment model."


class PredictSentimentResponse(BaseModel):
    sentiment: Sentiment = Field(..., description=_SENTIMENT_DESCRIPTION)
    confidence: float = Field(..., ge=0.0, le=1.0, description=_CONFIDENCE_DESCRIPTION)
    model_used: str = Field(..., description=_MODEL_USED_DESCRIPTION)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "sentiment": "positive",
                    "confidence": 0.94,
                    "model_used": "tfidf-logreg-sentiment-v1",
                }
            ]
        }
    )


class SentimentBatchItem(TextRequest):
    """One feedback item for the batch endpoint (seed backfill)."""

    id: str = Field(..., min_length=1, description="Feedback id, echoed in results.")
    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_SENTIMENT_TEXT_LENGTH,
        description="Participant feedback text (1-1000 characters after trimming).",
    )


class SentimentBatchRequest(BaseModel):
    items: list[SentimentBatchItem] = Field(
        ..., min_length=1, max_length=100, description="1-100 feedback items."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {"id": "fb_001", "text": "Acaranya seru banget!"},
                        {"id": "fb_002", "text": "Kecewa, acaranya molor lama."},
                    ]
                }
            ]
        }
    )


class SentimentBatchItemResult(BaseModel):
    """Classification result for one batch item."""

    id: str = Field(..., description="Feedback id from the request.")
    sentiment: Sentiment = Field(..., description=_SENTIMENT_DESCRIPTION)
    confidence: float = Field(..., ge=0.0, le=1.0, description=_CONFIDENCE_DESCRIPTION)


class SentimentBatchResponse(BaseModel):
    results: list[SentimentBatchItemResult] = Field(
        ..., description="One result per request item, in request order."
    )
    model_used: str = Field(..., description=_MODEL_USED_DESCRIPTION)

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "results": [
                        {"id": "fb_001", "sentiment": "positive", "confidence": 0.94},
                        {"id": "fb_002", "sentiment": "negative", "confidence": 0.88},
                    ],
                    "model_used": "tfidf-logreg-sentiment-v1",
                }
            ]
        }
    )
