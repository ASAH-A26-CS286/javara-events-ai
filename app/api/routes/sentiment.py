import logging

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from app.core.errors import error_response
from app.ml.sentiment_classifier import SentimentClassifierService
from app.schemas.common import error_responses
from app.schemas.sentiment import (
    PredictSentimentRequest,
    PredictSentimentResponse,
    SentimentBatchRequest,
    SentimentBatchResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sentiment"])

_NOT_READY_MESSAGE = "Sentiment classification model is not loaded"
_NOT_READY_RESPONSES = error_responses(503, message_503=_NOT_READY_MESSAGE)


def _loaded_classifier(request: Request) -> SentimentClassifierService | None:
    """The classifier loaded at startup, or None when loading failed."""
    models_loaded = getattr(request.app.state, "models_loaded", {})
    if not models_loaded.get("sentiment", False):
        return None
    return getattr(request.app.state, "sentiment_classifier", None)


def _not_ready() -> JSONResponse:
    logger.warning("Sentiment prediction rejected: model not ready")
    return error_response(
        status.HTTP_503_SERVICE_UNAVAILABLE, "MODEL_NOT_READY", _NOT_READY_MESSAGE
    )


def _inference_failed(message: str) -> JSONResponse:
    logger.exception(message)
    return error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_SERVER_ERROR",
        "Internal server error",
    )


@router.post(
    "/predict-sentiment",
    summary="Classify the sentiment of a participant feedback",
    description=(
        "Labels one feedback text `positive` or `negative` using the trained "
        "`tfidf-logreg-sentiment-v1` model. `event_id` is log-only. Returns "
        "`503 MODEL_NOT_READY` when the sentiment model failed to load at startup."
    ),
    response_model=PredictSentimentResponse,
    response_description="Predicted sentiment of the feedback.",
    responses=_NOT_READY_RESPONSES,
)
def predict_sentiment(
    payload: PredictSentimentRequest, request: Request
) -> PredictSentimentResponse | JSONResponse:
    classifier = _loaded_classifier(request)
    if classifier is None:
        return _not_ready()
    if payload.event_id is not None:
        logger.info("sentiment request for event %s", payload.event_id)
    try:
        return classifier.predict(payload.text)
    except Exception:
        return _inference_failed("Sentiment prediction failed")


@router.post(
    "/predict-sentiment/batch",
    summary="Classify up to 100 feedback items (seed backfill)",
    description=(
        "Same classifier as `/predict-sentiment`, applied to 1-100 items. Results "
        "keep the request order and echo each item's `id`. Returns "
        "`503 MODEL_NOT_READY` when the sentiment model failed to load at startup."
    ),
    response_model=SentimentBatchResponse,
    response_description="One result per item, in request order.",
    responses=_NOT_READY_RESPONSES,
)
def predict_sentiment_batch(
    payload: SentimentBatchRequest, request: Request
) -> SentimentBatchResponse | JSONResponse:
    classifier = _loaded_classifier(request)
    if classifier is None:
        return _not_ready()
    try:
        results = classifier.predict_batch(
            [(item.id, item.text) for item in payload.items]
        )
    except Exception:
        return _inference_failed("Sentiment batch prediction failed")
    return SentimentBatchResponse(results=results, model_used=classifier.model_used)
