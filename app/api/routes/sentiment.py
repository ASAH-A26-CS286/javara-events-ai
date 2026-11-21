from fastapi import APIRouter

from app.schemas.sentiment import PredictSentimentRequest, PredictSentimentResponse
from app.services.mock_classifier import predict_sentiment_mock

router = APIRouter(tags=["sentiment"])


@router.post(
    "/predict-sentiment",
    summary="Classify the sentiment of a participant feedback",
    response_model=PredictSentimentResponse,
)
def predict_sentiment(request: PredictSentimentRequest) -> PredictSentimentResponse:
    # MOCK: keyword classifier until the trained model lands (<= 8 Dec).
    sentiment, confidence = predict_sentiment_mock(request.text)
    return PredictSentimentResponse(sentiment=sentiment, confidence=confidence)
