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
    description=(
        "Scores the 5 intents (`tanya_event`, `cara_daftar`, `info_javara`, "
        "`hubungi_admin`, `di_luar_konteks`). `is_confident` is false when "
        "`confidence` is below `threshold`. For model testing and demos: `/chat` "
        "already classifies intent, so the back-end does not call this in the "
        'production flow. Returns `model_used: "mock"` until the trained model '
        "is loaded."
    ),
    response_model=PredictIntentResponse,
)
def predict_intent(request: PredictIntentRequest) -> PredictIntentResponse:
    # MOCK: keyword classifier until the trained model lands.
    intent, confidence, scores = predict_intent_mock(request.text)
    return PredictIntentResponse(
        intent=intent,
        confidence=confidence,
        is_confident=confidence >= CONFIDENCE_THRESHOLD,
        threshold=CONFIDENCE_THRESHOLD,
        model_used=MOCK_MODEL_USED,
        scores=scores,
    )
