import logging

from fastapi import APIRouter

from app.schemas.sentiment import (
    PredictSentimentRequest,
    PredictSentimentResponse,
    SentimentBatchItemResult,
    SentimentBatchRequest,
    SentimentBatchResponse,
)
from app.services.mock_classifier import MOCK_MODEL_USED, predict_sentiment_mock

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sentiment"])


@router.post(
    "/predict-sentiment",
    summary="Classify the sentiment of a participant feedback",
    description=(
        "Labels one feedback text `positive` or `negative`. `event_id` is only "
        'logged. Returns `model_used: "mock"` until the trained model is loaded.'
    ),
    response_model=PredictSentimentResponse,
)
def predict_sentiment(request: PredictSentimentRequest) -> PredictSentimentResponse:
    # MOCK: keyword classifier until the trained model lands.
    # event_id is log-only per the API contract.
    if request.event_id is not None:
        logger.info("sentiment request for event %s", request.event_id)
    sentiment, confidence = predict_sentiment_mock(request.text)
    return PredictSentimentResponse(
        sentiment=sentiment,
        confidence=confidence,
        model_used=MOCK_MODEL_USED,
    )


@router.post(
    "/predict-sentiment/batch",
    summary="Classify up to 100 feedback items (seed backfill)",
    description=(
        "Same classifier as `/predict-sentiment`, applied to 1-100 items. Results "
        "keep the request order and echo each item's `id`."
    ),
    response_model=SentimentBatchResponse,
)
def predict_sentiment_batch(
    request: SentimentBatchRequest,
) -> SentimentBatchResponse:
    # MOCK: same keyword classifier, applied per item in request order.
    results = []
    for item in request.items:
        sentiment, confidence = predict_sentiment_mock(item.text)
        results.append(
            SentimentBatchItemResult(
                id=item.id, sentiment=sentiment, confidence=confidence
            )
        )
    return SentimentBatchResponse(results=results, model_used=MOCK_MODEL_USED)
