"""Promotional image generator.

Per ratio, in parallel: Gemini (primary) -> Gemini (backup) -> bundled
default background, then the event text is composited on top. If
compositing fails on a generated background, it is retried once on the
default background. A ratio is reported as failed only when that last
attempt fails too, so provider errors, quota and timeouts never surface
as HTTP errors.

The layout archetype is chosen from the event before generation, because
it decides both the background composition (where text space is left
empty) and the text layout. The default background is made for
DEFAULT_ARCHETYPE, so compositing on it always uses that archetype.
"""

import asyncio
import base64
import logging
import random
import time
from dataclasses import dataclass
from pathlib import Path
from string import Template

from app.core.config import get_settings
from app.core.themes import theme_label
from app.prompts import load_json, load_text
from app.providers import gemini
from app.schemas.generate import (
    DEFAULT_BACKGROUND_MODEL,
    MAX_IMAGE_BYTES,
    GenerateImageRequest,
    GenerateImageResponse,
    ImageRatio,
    ImageResult,
    PromoEvent,
)
from app.services import image_compose
from app.services.fallback import Step, run_with_fallback

logger = logging.getLogger(__name__)

PROMPT_FILE = "image_v2.txt"
LAYOUT_FILE = image_compose.LAYOUT_FILE
PROMPT_VERSION = "image_v2"

BACKGROUNDS_DIR = Path(__file__).resolve().parents[1] / "assets" / "backgrounds"
DEFAULT_ARCHETYPE = "V1_EDITORIAL_DARK"

_FORMATS = {
    ImageRatio.PORTRAIT_4_5: "portrait 4:5 Instagram feed post",
    ImageRatio.STORY_9_16: "vertical 9:16 Instagram story",
}

# Checked in order against the event title and theme; first match wins,
# no match -> DEFAULT_ARCHETYPE. Keywords map Indonesian/English event words
# to the archetypes' routing_tags in the layout spec.
_ARCHETYPE_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("V4_SPLIT_PANEL", ("festival", "kolaborasi", "collab")),
    (
        "V3_BOTANICAL_LIGHT",
        ("pasar", "market", "pop-up", "popup", "bazar", "komunitas", "petani"),
    ),
    (
        "V2_ATMOSPHERIC_CENTER",
        (
            "hutan",
            "forest",
            "alam",
            "konservasi",
            "masyarakat adat",
            "long table",
            "jamuan",
        ),
    ),
)

# Used when is_regenerate is set so a new draft does not repeat the old one.
_VARIATIONS = (
    "a different camera angle than a typical overhead shot",
    "a different hero ingredient or dish than the most obvious choice",
    "a different time-of-day light, such as late afternoon golden light",
    "a different surface and props arrangement",
)


@dataclass(frozen=True)
class _Background:
    data: bytes
    archetype: str
    model_used: str
    fallback_used: bool


# ---------------------------------------------------------------- prompt input


def choose_archetype(event: PromoEvent) -> str:
    text = f"{event.title} {event.theme or ''}".casefold()
    for archetype, keywords in _ARCHETYPE_KEYWORDS:
        if any(keyword in text for keyword in keywords):
            return archetype
    return DEFAULT_ARCHETYPE


def variation_instruction(is_regenerate: bool, rng: random.Random | None = None) -> str:
    if not is_regenerate:
        return ""
    choice = (rng or random).choice(_VARIATIONS)
    return f"\nThis is a new version of an earlier image for the same event: use {choice}.\n"


def build_image_prompt(
    event: PromoEvent, ratio: ImageRatio, archetype: str, variation: str = ""
) -> str:
    contract = load_json(LAYOUT_FILE)["archetypes"][archetype]["ai_prompt_contract"]
    subject = event.title
    theme = theme_label(event.theme)
    if theme and theme.casefold() not in event.title.casefold():
        subject += f" ({theme})"
    return Template(load_text(PROMPT_FILE)).substitute(
        format=_FORMATS[ratio],
        subject=subject,
        composition=contract["composition"],
        negative_prompt=contract["negative_prompt"],
        variation=variation,
    )


# ----------------------------------------------------------------- background


def load_default_background(ratio: ImageRatio) -> bytes:
    """Bundled background for DEFAULT_ARCHETYPE; any image format Pillow reads."""
    stem = "default_" + ratio.value.replace(":", "x")
    matches = sorted(BACKGROUNDS_DIR.glob(f"{stem}.*"))
    if not matches:
        raise FileNotFoundError(f"no default background {stem}.* in {BACKGROUNDS_DIR}")
    return matches[0].read_bytes()


async def _generate_background(
    request: GenerateImageRequest, ratio: ImageRatio, archetype: str, deadline: float
) -> _Background:
    settings = get_settings()
    step_timeout = settings.image_step_timeout_seconds
    prompt = build_image_prompt(
        request.event, ratio, archetype, variation_instruction(request.is_regenerate)
    )

    def gemini_step(model: str) -> Step[bytes]:
        return Step(
            name=model,
            run=lambda: gemini.generate_image(
                prompt, model=model, aspect_ratio=ratio.value, timeout=step_timeout
            ),
            timeout=step_timeout,
        )

    result = await run_with_fallback(
        f"image {ratio.value}",
        steps=[
            gemini_step(settings.gemini_image_model),
            gemini_step(settings.gemini_image_fallback_model),
        ],
        final=lambda: load_default_background(ratio),
        final_name=DEFAULT_BACKGROUND_MODEL,
        deadline=deadline,
    )
    is_default = result.model_used == DEFAULT_BACKGROUND_MODEL
    return _Background(
        data=result.value,
        archetype=DEFAULT_ARCHETYPE if is_default else archetype,
        model_used=result.model_used,
        fallback_used=result.fallback_used,
    )


# ------------------------------------------------------------------ compositing


async def _compose(
    background: _Background,
    event: PromoEvent,
    ratio: ImageRatio,
    ends_at: float,
) -> bytes:
    """Composite in a worker thread within the compose budget and the deadline."""
    loop = asyncio.get_running_loop()
    timeout = min(get_settings().image_compose_timeout_seconds, ends_at - loop.time())
    if timeout <= 0:
        raise TimeoutError("deadline reached before compositing")
    async with asyncio.timeout(timeout):
        png = await asyncio.to_thread(
            image_compose.compose, background.data, event, ratio, background.archetype
        )
    if len(png) > MAX_IMAGE_BYTES:
        raise ValueError(f"composited image is {len(png)} bytes")
    return png


def _default_background_for(ratio: ImageRatio) -> _Background:
    return _Background(
        data=load_default_background(ratio),
        archetype=DEFAULT_ARCHETYPE,
        model_used=DEFAULT_BACKGROUND_MODEL,
        fallback_used=True,
    )


async def _generate_one(
    request: GenerateImageRequest, ratio: ImageRatio, archetype: str, ends_at: float
) -> ImageResult:
    loop = asyncio.get_running_loop()
    settings = get_settings()
    op = f"image {ratio.value}"
    chain_deadline = ends_at - loop.time() - settings.image_compose_timeout_seconds

    try:
        background = await _generate_background(
            request, ratio, archetype, chain_deadline
        )
    except Exception as exc:  # noqa: BLE001 - default background missing/unreadable
        logger.error("%s: no background available: %s", op, exc, extra={"op": op})
        return ImageResult.failed(ratio, "No background image available")

    candidates: list[_Background | None] = [background]
    if background.model_used != DEFAULT_BACKGROUND_MODEL:
        candidates.append(None)  # default background, loaded only if needed

    for candidate in candidates:
        try:
            if candidate is None:
                candidate = _default_background_for(ratio)
            png = await _compose(candidate, request.event, ratio, ends_at)
        # Broad on purpose: a compositing bug must cost one ratio, not the request.
        except Exception as exc:  # noqa: BLE001
            reason = "timeout" if isinstance(exc, TimeoutError) else str(exc)
            logger.warning(
                "%s: compositing failed: %s",
                op,
                reason,
                extra={
                    "op": op,
                    "outcome": "compose_failed",
                    "reason": reason,
                    "error_type": type(exc).__name__,
                    "background": getattr(candidate, "model_used", None),
                },
            )
            continue
        return ImageResult.success(
            ratio,
            base64.b64encode(png).decode("ascii"),
            model_used=candidate.model_used,
            fallback_used=candidate.fallback_used,
        )

    return ImageResult.failed(ratio, "Image could not be composited")


# ------------------------------------------------------------------ service


async def generate_images(request: GenerateImageRequest) -> GenerateImageResponse:
    started = time.perf_counter()
    loop = asyncio.get_running_loop()
    ends_at = loop.time() + get_settings().image_deadline_seconds
    archetype = choose_archetype(request.event)

    images = await asyncio.gather(
        *(_generate_one(request, ratio, archetype, ends_at) for ratio in request.ratios)
    )

    latency_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        "images generated for event %s",
        request.event.id,
        extra={
            "event_id": request.event.id,
            "archetype": archetype,
            "prompt_version": PROMPT_VERSION,
            "is_regenerate": request.is_regenerate,
            "results": [
                {
                    "ratio": image.ratio.value,
                    "status": image.status.value,
                    "model_used": image.model_used,
                    "fallback_used": image.fallback_used,
                }
                for image in images
            ],
            "latency_ms": latency_ms,
        },
    )
    return GenerateImageResponse(images=list(images), latency_ms=latency_ms)
