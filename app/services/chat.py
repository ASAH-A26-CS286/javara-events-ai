"""Reply routing for POST /chat.

Routing follows the API contract:
- not confident (top model score below its threshold) -> clarification (no LLM)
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
from app.nlp import preprocess_text
from app.schemas.chat import (
    Channel,
    ChatRoute,
    EventContext,
    EventContextItem,
    UpcomingEventItem,
)
from app.schemas.intent import Intent, PredictIntentResponse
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


# Matched against preprocess_text() output, so slang such as "jdwl", "kpn",
# or "wiken" is already normalized to "jadwal", "kapan", "akhir pekan".
_EVENT_SIGNAL = re.compile(
    r"\b(jadwal|kapan|acara|event|workshop|kelas|weekend|akhir pekan|collab|tanggal|jam|mulai)\b"
)
_EVENT_GUARD_MARGIN = 0.25
# Intents that most often win narrowly over tanya_event on event questions.
_EVENT_GUARD_FROM = (Intent.INFO_JAVARA, Intent.DI_LUAR_KONTEKS)


@dataclass(frozen=True)
class GuardedIntent:
    intent: Intent
    confidence: float
    is_confident: bool
    guarded: bool = False


def apply_event_guard(message: str, prediction: PredictIntentResponse) -> GuardedIntent:
    """Route near-tie event questions to tanya_event.

    tanya_event is the weakest intent: event questions often lose narrowly to
    info_javara (when they mention Javara) or di_luar_konteks. When one of
    those wins by less than the margin over tanya_event and the preprocessed
    text has an event or time word, the message is treated as tanya_event.

    A redirected message reports the tanya_event score as `confidence`, but
    `is_confident` still follows the model's top score: the model was sure
    enough that the message is one of the two, and the guard picks between
    them. If the top score is below the threshold, the message still goes to
    clarification.
    """
    unchanged = GuardedIntent(
        intent=prediction.intent,
        confidence=prediction.confidence,
        is_confident=prediction.is_confident,
    )
    if prediction.intent not in _EVENT_GUARD_FROM:
        return unchanged
    event_score = prediction.scores.get(Intent.TANYA_EVENT.value, 0.0)
    runner_up = max(
        (
            score
            for label, score in prediction.scores.items()
            if label != prediction.intent.value
        ),
        default=0.0,
    )
    if (
        event_score == runner_up
        and prediction.confidence - event_score < _EVENT_GUARD_MARGIN
        and _EVENT_SIGNAL.search(preprocess_text(message))
    ):
        return GuardedIntent(
            intent=Intent.TANYA_EVENT,
            confidence=event_score,
            is_confident=prediction.is_confident,
            guarded=True,
        )
    return unchanged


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
    is_confident: bool,
    channel: Channel,
    event_context: EventContext,
    rag_index: rag.RagIndex | None,
    settings: Settings,
    deadline: float,
) -> ChatRouting:
    """deadline: seconds left for the reply; only the RAG route needs it."""
    if not is_confident:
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
