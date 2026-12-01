import time

from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import build_reply
from app.services.mock_classifier import CONFIDENCE_THRESHOLD, predict_intent_mock

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    summary="Answer a participant message via intent routing",
    description=(
        "Single-turn: no conversation history is kept. The message intent picks "
        "the route:\n\n"
        "- `tanya_event` -> answered from `event_context` (`event_context`)\n"
        "- `cara_daftar` -> template with the registration link (`template`)\n"
        "- `info_javara` -> knowledge-base answer (`rag`)\n"
        "- `hubungi_admin` -> `escalate`; on telegram `escalate_to_admin: true`, "
        "on web the reply points to the Telegram bot\n"
        "- `di_luar_konteks` -> polite decline (`out_of_scope`)\n"
        "- confidence below the threshold -> `clarification`\n\n"
        "The response carries the log metadata the back-end stores."
    ),
    response_model=ChatResponse,
)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    settings = get_settings()
    started = time.monotonic()
    # MOCK: keyword classifier until the trained model lands.
    intent, confidence, _scores = predict_intent_mock(payload.message)
    routing = await build_reply(
        message=payload.message,
        intent=intent,
        confidence=confidence,
        channel=payload.channel,
        event_context=payload.event_context,
        rag_index=getattr(request.app.state, "rag_index", None),
        settings=settings,
        deadline=settings.chat_deadline_seconds - (time.monotonic() - started),
    )
    return ChatResponse(
        reply=routing.reply,
        intent=intent,
        confidence=confidence,
        is_confident=confidence >= CONFIDENCE_THRESHOLD,
        route=routing.route,
        model_used=routing.model_used,
        fallback_used=routing.fallback_used,
        escalate_to_admin=routing.escalate_to_admin,
        latency_ms=int((time.monotonic() - started) * 1000),
    )
