"""FastAPI routes for /predict-sentiment and /predict-sentiment/batch (WBS 9.2.1)."""

import logging

from fastapi import APIRouter, status

from app.core.errors import error_response
from app.ml.sentiment_classifier import (
    SentimentInferenceError,
    SentimentModelLoadError,
    get_sentiment_classifier,
)
from app.schemas.sentiment import (
    PredictSentimentRequest,
    PredictSentimentResponse,
    SentimentBatchRequest,
    SentimentBatchResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sentiment"])


@router.post(
    "/predict-sentiment",
    summary="Classify the sentiment of a participant feedback",
    description=(
        "Labels one feedback text `positive` or `negative` using the trained "
        "`tfidf-logreg-sentiment-v1` model. `event_id` is log-only."
    ),
    response_model=PredictSentimentResponse,
)
def predict_sentiment(request: PredictSentimentRequest) -> PredictSentimentResponse:
    if request.event_id is not None:
        logger.info("sentiment request for event %s", request.event_id)
    try:
        classifier = get_sentiment_classifier()
        return classifier.predict(request.text)
    except SentimentModelLoadError:
        logger.exception("Sentiment prediction rejected: model not ready")
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_NOT_READY",
            "Sentiment classification model is not loaded",
        )
    except SentimentInferenceError:
        logger.exception("Sentiment prediction failed")
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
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
    try:
        classifier = get_sentiment_classifier()
        results = classifier.predict_batch(
            [(item.id, item.text) for item in request.items]
        )
    except SentimentModelLoadError:
        logger.exception("Sentiment batch rejected: model not ready")
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_NOT_READY",
            "Sentiment classification model is not loaded",
        )
    except SentimentInferenceError:
        logger.exception("Sentiment batch prediction failed")
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
        )
    return SentimentBatchResponse(results=results, model_used=classifier.model_used)
