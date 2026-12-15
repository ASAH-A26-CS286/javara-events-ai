import logging
import time

from fastapi import APIRouter, Request, status

from app.core.config import get_settings
from app.core.errors import error_response
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import error_responses
from app.services.chat import apply_event_guard, build_reply

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    summary="Answer a participant message via intent routing",
    description=(
        "Single-turn: no conversation history is kept. The message intent picks "
        "the route:\n\n"
        "- `tanya_event` -> answered from the request's `event_context` "
        "(route `event_context`)\n"
        "- `cara_daftar` -> template with the registration link (`template`)\n"
        "- `info_javara` -> knowledge-base answer (`rag`)\n"
        "- `hubungi_admin` -> `escalate`; on telegram `escalate_to_admin: true`, "
        "on web the reply points to the Telegram bot\n"
        "- `di_luar_konteks` -> polite decline (`out_of_scope`)\n"
        "- confidence below the model threshold -> `clarification`\n\n"
        "Event guard: when `info_javara` or `di_luar_konteks` wins by less than "
        "0.25 over `tanya_event` and the message mentions an event or time "
        "(e.g. `kapan`, `jadwal`, `workshop`, also as slang), the message is "
        "routed as `tanya_event`. `confidence` is then the `tanya_event` score "
        "and `is_confident` follows the model's top score.\n\n"
        "Returns `503 MODEL_NOT_READY` when the intent model is not loaded. "
        "The response carries the log metadata the back-end stores."
    ),
    response_model=ChatResponse,
    response_description="Reply plus the routing metadata the back-end logs.",
    responses=error_responses(503),
)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    settings = get_settings()
    started = time.monotonic()
    models_loaded = getattr(request.app.state, "models_loaded", {})
    classifier = getattr(request.app.state, "intent_classifier", None)
    if classifier is None or not models_loaded.get("intent", False):
        logger.warning("Chat rejected: intent model not ready")
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "MODEL_NOT_READY",
            "Intent classification model is not loaded",
        )
    try:
        result = classifier.predict(payload.message)
    except Exception:
        logger.exception("Chat intent classification failed")
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
        )
    guarded = apply_event_guard(payload.message, result)
    if guarded.guarded:
        logger.info(
            "Chat event guard redirected intent",
            extra={
                "model_intent": result.intent.value,
                "routed_intent": guarded.intent.value,
            },
        )
    routing = await build_reply(
        message=payload.message,
        intent=guarded.intent,
        is_confident=guarded.is_confident,
        channel=payload.channel,
        event_context=payload.event_context,
        rag_index=getattr(request.app.state, "rag_index", None),
        settings=settings,
        deadline=settings.chat_deadline_seconds - (time.monotonic() - started),
    )
    return ChatResponse(
        reply=routing.reply,
        intent=guarded.intent,
        confidence=guarded.confidence,
        is_confident=guarded.is_confident,
        route=routing.route,
        model_used=routing.model_used,
        fallback_used=routing.fallback_used,
        escalate_to_admin=routing.escalate_to_admin,
        latency_ms=int((time.monotonic() - started) * 1000),
    )
