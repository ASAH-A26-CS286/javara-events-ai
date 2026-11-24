from fastapi import APIRouter

from app.schemas.intent import PredictIntentRequest, PredictIntentResponse
from app.services.mock_classifier import (
    CONFIDENCE_THRESHOLD,
    MOCK_MODEL_USED,
    predict_intent_mock,
)

router = APIRouter(tags=["intent"])


@router.post(
    "/predict-intent",
    summary="Classify the intent of a participant message",
    response_model=PredictIntentResponse,
)
def predict_intent(request: PredictIntentRequest) -> PredictIntentResponse:
    # MOCK: keyword classifier until the trained model lands (6.4.1, <= 7 Dec).
    intent, confidence, scores = predict_intent_mock(request.text)
    return PredictIntentResponse(
        intent=intent,
        confidence=confidence,
        is_confident=confidence >= CONFIDENCE_THRESHOLD,
        threshold=CONFIDENCE_THRESHOLD,
        model_used=MOCK_MODEL_USED,
        scores=scores,
    )
