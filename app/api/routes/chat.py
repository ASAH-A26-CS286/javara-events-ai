from fastapi import APIRouter

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import build_reply
from app.services.mock_classifier import predict_intent_mock

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    summary="Answer a participant message via intent routing",
    response_model=ChatResponse,
)
def chat(request: ChatRequest) -> ChatResponse:
    # MOCK: keyword classifier until the trained model lands (6.4.1, <= 7 Dec).
    intent, confidence = predict_intent_mock(request.text)
    reply, action = build_reply(
        intent=intent,
        confidence=confidence,
        channel=request.channel,
        event_context=request.event_context,
    )
    return ChatResponse(
        intent=intent, confidence=confidence, reply=reply, action=action
    )
