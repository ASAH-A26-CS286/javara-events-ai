import logging
import time

from fastapi import APIRouter, Request, status

from app.core.errors import error_response
from app.schemas.common import error_responses
from app.schemas.intent import PredictIntentRequest, PredictIntentResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["intent"])


@router.post(
    "/predict-intent",
    summary="Classify the intent of a participant message",
    description=(
        "Classify a participant message into one of five Javara intents "
        "(`tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`, "
        "`di_luar_konteks`) using the trained tfidf-logreg-v1 model. "
        "`is_confident` is false when `confidence` is below `threshold`. "
        "For model testing and demos: `/chat` already classifies intent, "
        "so the back-end does not call this in the production flow."
    ),
    response_model=PredictIntentResponse,
    response_description="Predicted intent with per-class scores.",
    responses=error_responses(503),
)
def predict_intent(
    request: Request, payload: PredictIntentRequest
) -> PredictIntentResponse:
    started = time.perf_counter()
    models_loaded = getattr(request.app.state, "models_loaded", {})
    classifier = getattr(request.app.state, "intent_classifier", None)

    if classifier is None or not models_loaded.get("intent", False):
        logger.warning(
            "Intent prediction rejected: model not ready",
            extra={
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "status": "model_not_ready",
            },
        )
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_NOT_READY",
            "Intent classification model is not loaded",
        )

    try:
        result = classifier.predict(payload.text)
    except Exception:
        logger.exception(
            "Intent prediction failed",
            extra={
                "model_name": classifier.model_name,
                "model_version": classifier.model_version,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "status": "error",
            },
        )
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
        )

    logger.info(
        "Intent classified",
        extra={
            "model_name": classifier.model_name,
            "model_version": classifier.model_version,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "status": "success",
            "predicted_intent": result.intent.value,
            "is_confident": result.is_confident,
        },
    )
    return result
