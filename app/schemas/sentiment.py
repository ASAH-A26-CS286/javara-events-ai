from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import TextRequest


class Sentiment(str, Enum):
    POSITIF = "positif"
    NEGATIF = "negatif"


class PredictSentimentRequest(TextRequest):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"text": "Acaranya seru banget!"}]}
    )


class PredictSentimentResponse(BaseModel):
    sentiment: Sentiment
    confidence: float = Field(..., ge=0.0, le=1.0)
