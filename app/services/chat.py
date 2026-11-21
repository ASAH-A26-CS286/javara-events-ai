"""Reply routing for POST /chat (mock-backed).

Routing follows the agreed intent definitions (Definisi Intent v0.1):
- confidence below threshold -> ask a clarifying question
- tanya_event -> answer from the event context sent by the back-end
- cara_daftar / info_javara -> template answers (no LLM, per 6.4.2)
- hubungi_admin -> forward (Telegram) or redirect to the Telegram bot (web)
- di_luar_konteks -> polite decline

info_javara keeps the template answer until RAG is ready (8.3.1).
"""

from app.schemas.chat import Channel, ChatAction, EventContext
from app.schemas.intent import Intent
from app.services.mock_classifier import CONFIDENCE_THRESHOLD

_CLARIFY_REPLY = (
    "Maaf, saya belum paham maksud Anda. Apakah Anda bertanya tentang "
    "info event, cara mendaftar, atau tentang Javara?"
)

_CARA_DAFTAR_REPLY = (
    "Untuk mendaftar event, buka halaman event di website Javara, isi formulir "
    "pendaftaran (nama dan kontak), lalu kirim. Pendaftaran gratis dan tanpa tiket. "
    "Setelah berhasil, Anda akan melihat halaman sukses pendaftaran."
)

_INFO_JAVARA_REPLY = (
    "Javara adalah UMKM pangan yang memasarkan produk natural, organik, dan artisan "
    "dari berbagai daerah di Indonesia. Flagship store kami ada di Kemang, Jakarta "
    "Selatan. Untuk pertanyaan lebih lanjut, silakan hubungi admin."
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


def _tanya_event_reply(event_context: EventContext | None) -> str:
    if event_context is None or event_context.title is None:
        return (
            "Event Javara yang mana yang Anda maksud? Anda bisa melihat daftar "
            "event di halaman event website kami."
        )
    details = []
    if event_context.date is not None:
        details.append(f"tanggal {event_context.date}")
    if event_context.location is not None:
        details.append(f"lokasi {event_context.location}")
    if event_context.collaborator is not None:
        details.append(f"kolaborator {event_context.collaborator}")
    if details:
        return f"Event {event_context.title}: " + ", ".join(details) + "."
    return f"Event {event_context.title} tersedia di halaman event website kami."


def build_reply(
    intent: Intent,
    confidence: float,
    channel: Channel,
    event_context: EventContext | None,
) -> tuple[str, ChatAction]:
    if confidence < CONFIDENCE_THRESHOLD:
        return _CLARIFY_REPLY, ChatAction.CLARIFY
    if intent is Intent.TANYA_EVENT:
        return _tanya_event_reply(event_context), ChatAction.ANSWER
    if intent is Intent.CARA_DAFTAR:
        return _CARA_DAFTAR_REPLY, ChatAction.ANSWER
    if intent is Intent.INFO_JAVARA:
        return _INFO_JAVARA_REPLY, ChatAction.ANSWER
    if intent is Intent.HUBUNGI_ADMIN:
        if channel is Channel.TELEGRAM:
            return _FORWARD_TO_ADMIN_REPLY, ChatAction.FORWARD_TO_ADMIN
        return _REDIRECT_TO_TELEGRAM_REPLY, ChatAction.REDIRECT_TO_TELEGRAM
    return _DI_LUAR_KONTEKS_REPLY, ChatAction.DECLINE
