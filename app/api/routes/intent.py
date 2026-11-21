from fastapi import APIRouter

from app.schemas.intent import PredictIntentRequest, PredictIntentResponse
from app.services.mock_classifier import predict_intent_mock

router = APIRouter(tags=["intent"])


@router.post(
    "/predict-intent",
    summary="Classify the intent of a participant message",
    response_model=PredictIntentResponse,
)
def predict_intent(request: PredictIntentRequest) -> PredictIntentResponse:
    # MOCK: keyword classifier until the trained model lands (6.4.1, <= 7 Dec).
    intent, confidence = predict_intent_mock(request.text)
    return PredictIntentResponse(intent=intent, confidence=confidence)
