"""Promotional caption generator.

Chain: Gemini -> deterministic template. Every LLM caption is checked
before it is accepted: it must carry the event facts and must not borrow
names from the few-shot examples; a caption that fails the check counts
as a provider failure.
"""

import json
import logging
import re
import time
from string import Template

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.dates import format_date_id, format_time_id
from app.core.themes import theme_label
from app.prompts import format_brand, load_text, load_yaml
from app.providers import gemini
from app.schemas.generate import (
    MAX_CAPTION_LENGTH,
    CaptionEvent,
    GenerateCaptionRequest,
    GenerateCaptionResponse,
    LocationType,
)
from app.services.fallback import Step, run_with_fallback

logger = logging.getLogger(__name__)

PROMPT_FILE = "caption_v2.txt"
FEWSHOT_FILE = "caption_fewshot_v2.yaml"
BRAND_FILE = "brand_profile_v1.yaml"
PROMPT_VERSION = "caption_v2"

TEMPLATE_MODEL = "template"
REQUIRED_HASHTAG = "#JavaraIndonesia"
MAX_HASHTAGS = 6
KEMANG_ADDRESS = "Jl. Kemang Utara A No. 3, Jakarta Selatan"

# Hook styles rotated by `attempt` so a regenerated draft opens differently.
_HOOK_STYLES = (
    "pertanyaan yang memancing rasa ingin tahu",
    "kalimat naratif yang menggambarkan suasana event",
    "judul event yang langsung disebut",
    "pertanyaan sehari-hari yang dekat dengan pembaca",
)

_HASHTAG_WORD = re.compile(r"[^\W_]+")


class CaptionDraft(BaseModel):
    """JSON shape the prompt asks the LLM for."""

    caption: str
    hashtags: list[str]


class CaptionRejected(ValueError):
    """LLM output parsed but failed the content checks."""


# ---------------------------------------------------------------- prompt input


def event_to_prompt_data(event: CaptionEvent) -> dict:
    """Map API contract fields to the Indonesian keys the prompt uses.

    Date and time are WIB text, so the LLM never converts timezones itself.
    A theme code (e.g. workshop_tasting) is given as its label, so neither
    the LLM nor the template hashtag sees the code.
    """
    return {
        "judul": event.title,
        "tema": theme_label(event.theme),
        "deskripsi": event.description,
        "tanggal": format_date_id(event.scheduled_at),
        "jam_mulai": format_time_id(event.scheduled_at),
        "lokasi_nama": event.location_name,
        "lokasi_is_kemang": event.location_type == LocationType.JAVARA_STORE_KEMANG,
        "kolaborator": event.collaborator,
        "kuota": event.target_participants,
        "link_pendaftaran": event.registration_url,
    }


def _to_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _format_examples(fewshot: dict) -> str:
    blocks = []
    for i, ex in enumerate(fewshot["examples"], start=1):
        blocks.append(
            f'<contoh nomor="{i}" tipe="{ex["type"]}">\n'
            f"<event>\n{_to_json(ex['input'])}\n</event>\n"
            f"<output>\n{_to_json(ex['output'])}\n</output>\n"
            f"</contoh>"
        )
    return "\n\n".join(blocks)


def variation_instruction(is_regenerate: bool, attempt: int) -> str:
    if not is_regenerate:
        return ""
    style = _HOOK_STYLES[attempt % len(_HOOK_STYLES)]
    return (
        f"- Ini draft ke-{attempt} untuk event yang sama. Buat versi yang jelas berbeda "
        f"dari draft sebelumnya: buka dengan hook berupa {style}, dan susun ulang "
        f"kalimat paragraf inti serta penutup.\n"
    )


def build_caption_prompt(data: dict, variation: str = "") -> str:
    template = Template(load_text(PROMPT_FILE))
    return template.substitute(
        brand_profile=format_brand(load_yaml(BRAND_FILE)),
        examples=_format_examples(load_yaml(FEWSHOT_FILE)),
        event=_to_json(data),
        variation=variation,
    )


# ------------------------------------------------------------- output checks


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def parse_draft(raw: str) -> CaptionDraft:
    text = raw.strip()
    # JSON mode should not add a code fence, but strip one if it does.
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        return CaptionDraft.model_validate_json(text)
    except ValidationError as e:
        raise CaptionRejected("output is not the expected JSON") from e


def _clean_hashtags(tags: list[str]) -> list[str]:
    """Normalize to '#Word', drop duplicates, force #JavaraIndonesia, cap at 6."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        word = "".join(_HASHTAG_WORD.findall(tag))
        if not word:
            continue
        key = word.casefold()
        if key not in seen:
            seen.add(key)
            cleaned.append(f"#{word}")
    required_key = REQUIRED_HASHTAG[1:].casefold()
    cleaned = [t for t in cleaned if t[1:].casefold() != required_key]
    return [*cleaned[: MAX_HASHTAGS - 1], REQUIRED_HASHTAG]


def finalize_caption(draft: CaptionDraft, data: dict) -> str:
    """Validate an LLM draft against the event data; return the final caption.

    Raises CaptionRejected so the fallback chain moves on.
    """
    body = draft.caption.strip()
    if not body:
        raise CaptionRejected("empty caption")

    norm_body = _normalize(body)
    required = {
        "judul": data["judul"],
        "tanggal": data["tanggal"],
        "jam_mulai": data["jam_mulai"],
        "lokasi_nama": data["lokasi_nama"],
    }
    if data["link_pendaftaran"]:
        required["link_pendaftaran"] = data["link_pendaftaran"]
    missing = [k for k, v in required.items() if _normalize(v) not in norm_body]
    if missing:
        raise CaptionRejected(f"missing event facts: {', '.join(missing)}")

    norm_input = _normalize(_to_json(data))
    leaks = [
        m
        for m in load_yaml(FEWSHOT_FILE).get("leak_markers", [])
        if _normalize(m) in norm_body and _normalize(m) not in norm_input
    ]
    if leaks:
        raise CaptionRejected(f"copied few-shot names: {', '.join(leaks)}")

    # Hashtags go after the body; skip any the model already put in the body.
    tags = [t for t in _clean_hashtags(draft.hashtags) if t.casefold() not in norm_body]
    caption = f"{body}\n\n{' '.join(tags)}" if tags else body
    if len(caption) > MAX_CAPTION_LENGTH:
        raise CaptionRejected(f"caption too long ({len(caption)} chars)")
    return caption


# ---------------------------------------------------------------- template


def _hashtag_from(text: str | None, max_words: int = 4) -> str | None:
    words = _HASHTAG_WORD.findall(text or "")[:max_words]
    if not words:
        return None
    return "#" + "".join(w[0].upper() + w[1:] for w in words)


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def template_caption(data: dict) -> str:
    """Deterministic caption from event data: last step, never calls an LLM.

    With every field at its schema maximum the description no longer fits
    the 2,200-char limit, so it is dropped first; the rest always fits.
    """
    caption = _render_template(data, description_limit=600)
    if len(caption) > MAX_CAPTION_LENGTH:
        caption = _render_template(data, description_limit=0)
    return caption


def _render_template(data: dict, description_limit: int) -> str:
    intro = f"Yuk, ikuti {data['judul']}"
    if data["kolaborator"]:
        intro += f" bersama {data['kolaborator']}"
    intro += f" di {data['lokasi_nama']}."

    lines = [intro]
    if data["deskripsi"] and description_limit:
        lines += ["", _truncate(data["deskripsi"], description_limit)]
    lines += [
        "",
        f"🗓️ {data['tanggal']}",
        f"⏰ {data['jam_mulai']} WIB",
        f"📍 {data['lokasi_nama']}",
    ]
    if data["kuota"]:
        lines.append(f"👥 Kuota {data['kuota']} peserta")
    lines.append("")
    if data["link_pendaftaran"]:
        lines.append(f"📝 Daftar di sini: {data['link_pendaftaran']}")
    else:
        lines.append("📝 Info pendaftaran ada di link bio.")
    if not data["lokasi_is_kemang"]:
        lines += ["", f"Mampir juga ke Javara Store Kemang, {KEMANG_ADDRESS}."]

    tags = _clean_hashtags(
        [t for t in (_hashtag_from(data["judul"]), _hashtag_from(data["tema"])) if t]
        + ["#PanganLokal"]
    )
    return "\n".join(lines) + "\n\n" + " ".join(tags)


# ------------------------------------------------------------------ service


async def _gemini_caption(prompt: str, data: dict, timeout: float) -> str:
    raw = await gemini.generate_text(
        prompt, response_schema=CaptionDraft, timeout=timeout
    )
    return finalize_caption(parse_draft(raw), data)


async def generate_caption(request: GenerateCaptionRequest) -> GenerateCaptionResponse:
    started = time.perf_counter()
    settings = get_settings()

    data = event_to_prompt_data(request.event)
    prompt = build_caption_prompt(
        data, variation_instruction(request.is_regenerate, request.attempt)
    )
    step_timeout = settings.caption_step_timeout_seconds

    result = await run_with_fallback(
        "caption",
        steps=[
            Step(
                name=settings.gemini_model,
                run=lambda: _gemini_caption(prompt, data, step_timeout),
                timeout=step_timeout,
            ),
        ],
        final=lambda: template_caption(data),
        final_name=TEMPLATE_MODEL,
        deadline=settings.caption_deadline_seconds,
    )

    latency_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        "caption generated for event %s",
        request.event.id,
        extra={
            "event_id": request.event.id,
            "model_used": result.model_used,
            "fallback_used": result.fallback_used,
            "prompt_version": PROMPT_VERSION,
            "is_regenerate": request.is_regenerate,
            "attempt": request.attempt,
            "caption_chars": len(result.value),
            "latency_ms": latency_ms,
        },
    )
    return GenerateCaptionResponse(
        caption=result.value,
        model_used=result.model_used,
        fallback_used=result.fallback_used,
        latency_ms=latency_ms,
    )
