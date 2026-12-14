"""Reply routing for POST /chat.

Routing follows the API contract:
- confidence below threshold -> clarification (no LLM)
- tanya_event -> answer from event_context (rule-based, no LLM)
- cara_daftar -> template + registration link
- info_javara -> RAG: SLM -> Gemini -> template (app/services/rag.py)
- hubungi_admin -> escalate (Telegram: forward; web: redirect to the bot)
- di_luar_konteks -> polite decline (no LLM)

Only info_javara calls an LLM, so the other four intents keep working when
every LLM provider is down.

Event times in replies are written in WIB.
"""

import re
from dataclasses import dataclass

from app.core.config import Settings
from app.core.dates import format_wib
from app.schemas.chat import (
    Channel,
    ChatRoute,
    EventContext,
    EventContextItem,
    UpcomingEventItem,
)
from app.schemas.intent import Intent
from app.services import rag

_CLARIFY_REPLY = (
    "Maaf, saya belum yakin maksud pertanyaan Anda. Bisa ditulis ulang "
    "secara lengkap? Saya bisa membantu seputar acara Javara, cara "
    "mendaftar, atau info Javara Store Kemang."
)

_CARA_DAFTAR_REPLY = (
    "Untuk mendaftar event, buka halaman event di website Javara, isi formulir "
    "pendaftaran (nama dan kontak), lalu kirim. Pendaftaran gratis dan tanpa tiket. "
    "Setelah berhasil, Anda akan melihat halaman sukses pendaftaran."
)

_DI_LUAR_KONTEKS_REPLY = (
    "Maaf, saya hanya bisa membantu seputar event Javara, cara mendaftar, dan "
    "info tentang Javara. Ada yang bisa saya bantu terkait event?"
)

_FORWARD_TO_ADMIN_REPLY = (
    "Baik, pesan Anda saya teruskan ke tim admin Javara. Mereka akan membalas "
    "secepatnya lewat Telegram."
)

_REDIRECT_TO_TELEGRAM_REPLY = (
    "Untuk berbicara dengan tim admin, silakan lanjutkan lewat bot Telegram Javara. "
    "Tim kami akan membantu Anda di sana."
)


_EVENT_SIGNAL = re.compile(
    r"\b(jadwal|kapan|acara|event|workshop|kelas|weekend|akhir pekan|collab|tanggal|jam|mulai)\b",
    re.IGNORECASE,
)
_EVENT_GUARD_MARGIN = 0.25


def apply_event_guard(
    message: str, intent: Intent, scores: dict[str, float]
) -> tuple[Intent, float]:
    """Route near-tie info_javara predictions with event signals to tanya_event.

    tanya_event is the weakest intent and most often loses narrowly to
    info_javara on questions that mention Javara. When info_javara wins by
    less than the margin over tanya_event and the text carries an event or
    time signal, treat the message as tanya_event. Returns the (possibly
    flipped) intent and its score.

    `scores` is keyed by intent value (plain strings), as the classifier
    returns it.
    """
    if intent is not Intent.INFO_JAVARA:
        return intent, scores[intent.value]
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    if (
        len(ranked) > 1
        and ranked[1][0] == Intent.TANYA_EVENT.value
        and ranked[0][1] - ranked[1][1] < _EVENT_GUARD_MARGIN
        and _EVENT_SIGNAL.search(message)
    ):
        return Intent.TANYA_EVENT, ranked[1][1]
    return intent, scores[intent.value]


@dataclass
class ChatRouting:
    reply: str
    route: ChatRoute
    model_used: str
    escalate_to_admin: bool = False
    fallback_used: bool = False


def _describe_event(event: EventContextItem | UpcomingEventItem) -> str:
    """One line: title + WIB date when known."""
    when = format_wib(event.scheduled_at)
    if when:
        return f"{event.title} pada {when}"
    return event.title


def _tanya_event_reply(event_context: EventContext) -> str:
    current = event_context.current_event
    if current is not None:
        parts = [f"Event {current.title}"]
        when = format_wib(current.scheduled_at)
        if when:
            parts.append(f"dijadwalkan {when}")
        if current.location_name:
            parts.append(f"di {current.location_name}")
        if current.collaborator:
            parts.append(f"bersama {current.collaborator}")
        reply = " ".join(parts) + "."
        if current.registration_url:
            reply += f" Daftar di {current.registration_url}."
        return reply
    if event_context.upcoming_events:
        lines = ["Event Javara terdekat:"]
        for event in event_context.upcoming_events[:3]:
            lines.append(f"- {_describe_event(event)}")
        first_url = event_context.upcoming_events[0].registration_url
        if first_url:
            lines.append(f"Pendaftaran: {first_url}")
        return "\n".join(lines)
    if event_context.registered_events:
        lines = ["Acara yang sudah kamu daftarkan:"]
        for event in event_context.registered_events[:3]:
            lines.append(f"- {_describe_event(event)}")
        return "\n".join(lines)
    return (
        "Event Javara yang mana yang Anda maksud? Anda bisa melihat daftar "
        "event di halaman event website kami."
    )


def _registration_url(event_context: EventContext) -> str | None:
    if event_context.current_event is not None:
        return event_context.current_event.registration_url
    if event_context.upcoming_events:
        return event_context.upcoming_events[0].registration_url
    return None


def _cara_daftar_reply(event_context: EventContext) -> str:
    url = _registration_url(event_context)
    if url:
        return _CARA_DAFTAR_REPLY + f" Link pendaftaran: {url}"
    return _CARA_DAFTAR_REPLY


async def build_reply(
    *,
    message: str,
    intent: Intent,
    confidence: float,
    channel: Channel,
    event_context: EventContext,
    rag_index: rag.RagIndex | None,
    settings: Settings,
    deadline: float,
    threshold: float,
) -> ChatRouting:
    """deadline: seconds left for the reply; only the RAG route needs it."""
    if confidence < threshold:
        return ChatRouting(
            reply=_CLARIFY_REPLY, route=ChatRoute.CLARIFICATION, model_used="template"
        )
    if intent is Intent.TANYA_EVENT:
        return ChatRouting(
            reply=_tanya_event_reply(event_context),
            route=ChatRoute.EVENT_CONTEXT,
            model_used="rule-based",
        )
    if intent is Intent.CARA_DAFTAR:
        return ChatRouting(
            reply=_cara_daftar_reply(event_context),
            route=ChatRoute.TEMPLATE,
            model_used="template",
        )
    if intent is Intent.INFO_JAVARA:
        result = await rag.answer_question(
            message, event_context, rag_index, settings, deadline=deadline
        )
        return ChatRouting(
            reply=result.reply,
            route=ChatRoute.RAG,
            model_used=result.model_used,
            fallback_used=result.fallback_used,
        )
    if intent is Intent.HUBUNGI_ADMIN:
        if channel is Channel.TELEGRAM:
            return ChatRouting(
                reply=_FORWARD_TO_ADMIN_REPLY,
                route=ChatRoute.ESCALATE,
                model_used="template",
                escalate_to_admin=True,
            )
        return ChatRouting(
            reply=_REDIRECT_TO_TELEGRAM_REPLY,
            route=ChatRoute.ESCALATE,
            model_used="template",
        )
    return ChatRouting(
        reply=_DI_LUAR_KONTEKS_REPLY,
        route=ChatRoute.OUT_OF_SCOPE,
        model_used="template",
    )
