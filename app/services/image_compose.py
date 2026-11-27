"""Event text compositing for promotional images.

compose() turns a generated or default background into the final poster:
crop/resize to the ratio's canvas (IMAGE_SIZES), place the event text and
logo following the archetype in layout_spec_v2.json, and encode as PNG.
"""

from app.schemas.generate import ImageRatio, PromoEvent


class ComposeError(Exception):
    """The background could not be turned into a poster (e.g. unreadable image)."""


def compose(
    background: bytes, event: PromoEvent, ratio: ImageRatio, archetype: str
) -> bytes:
    """Return the final PNG bytes at IMAGE_SIZES[ratio].

    Runs in a worker thread, so it may block. Raise ComposeError (or any
    exception) on failure; the caller retries once with the default
    background before reporting the ratio as failed.
    """
    raise NotImplementedError("text compositing is not implemented yet")
