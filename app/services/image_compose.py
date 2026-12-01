"""Poster compositing for promotional images.

compose() turns a generated or default background into the final poster:
crop/resize to the ratio's canvas (IMAGE_SIZES) and encode as PNG.

The event text and logo layer (placed per archetype from layout_spec_v2.json)
is on hold, so posters are currently background-only. Add that layer inside
compose(), after the background is fitted to the canvas.
"""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

from app.schemas.generate import IMAGE_SIZES, ImageRatio, PromoEvent


class ComposeError(Exception):
    """The background could not be turned into a poster (e.g. unreadable image)."""


def fit_to_canvas(background: bytes, ratio: ImageRatio) -> Image.Image:
    """Decode the background and center-crop/resize it to fill the canvas.

    Gemini returns images close to, but not exactly at, the canvas size, and
    the back-end rejects any other dimensions, so this always runs.
    """
    try:
        with Image.open(io.BytesIO(background)) as img:
            img.load()
            # Flatten transparency or palettes; the poster is an opaque PNG.
            rgb = img.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ComposeError(f"unreadable background: {exc}") from exc
    return ImageOps.fit(rgb, IMAGE_SIZES[ratio], Image.Resampling.LANCZOS)


def encode_png(img: Image.Image) -> bytes:
    buffer = io.BytesIO()
    # No optimize=True: it costs ~4x the encode time for ~2% smaller files,
    # and compositing has a 3 s budget.
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def compose(
    background: bytes, event: PromoEvent, ratio: ImageRatio, archetype: str
) -> bytes:
    """Return the final PNG bytes at IMAGE_SIZES[ratio].

    Runs in a worker thread, so it may block. Raise ComposeError (or any
    exception) on failure; the caller retries once with the default
    background before reporting the ratio as failed.

    `event` and `archetype` are for the text layer, which is on hold.
    """
    poster = fit_to_canvas(background, ratio)
    return encode_png(poster)
