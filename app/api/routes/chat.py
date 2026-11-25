import time

from fastapi import APIRouter

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import build_reply
from app.services.mock_classifier import CONFIDENCE_THRESHOLD, predict_intent_mock

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    summary="Answer a participant message via intent routing",
    response_model=ChatResponse,
)
def chat(request: ChatRequest) -> ChatResponse:
    started = time.monotonic()
    # MOCK: keyword classifier until the trained model lands (6.4.1, <= 7 Dec).
    intent, confidence, _scores = predict_intent_mock(request.message)
    routing = build_reply(
        intent=intent,
        confidence=confidence,
        channel=request.channel,
        event_context=request.event_context,
    )
    return ChatResponse(
        reply=routing.reply,
        intent=intent,
        confidence=confidence,
        is_confident=confidence >= CONFIDENCE_THRESHOLD,
        route=routing.route,
        model_used=routing.model_used,
        fallback_used=False,
        escalate_to_admin=routing.escalate_to_admin,
        latency_ms=int((time.monotonic() - started) * 1000),
    )
