"""Poster compositing: canvas fit, PNG encoding, and the endpoint with the real compositor."""

import base64
import io

import pytest
from fastapi import status
from PIL import Image

from app.providers import gemini
from app.schemas.generate import (
    DEFAULT_BACKGROUND_MODEL,
    IMAGE_SIZES,
    MAX_IMAGE_BYTES,
    ImageRatio,
    PromoEvent,
)
from app.services import image as svc
from app.services import image_compose

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py

EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi & Komunitas Pangan Lokal",
}


def _image_bytes(size, mode="RGB", fmt="PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, size).save(buffer, format=fmt)
    return buffer.getvalue()


def _open(png: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(png))
    img.load()
    return img


def _compose(background: bytes, ratio: ImageRatio) -> bytes:
    return image_compose.compose(
        background, PromoEvent(**EVENT), ratio, svc.DEFAULT_ARCHETYPE
    )


@pytest.mark.parametrize("ratio", list(ImageRatio))
@pytest.mark.parametrize(
    ("size", "mode", "fmt"),
    [
        ((928, 1152), "RGB", "JPEG"),  # smaller than the canvas, near 4:5
        ((768, 1376), "RGB", "PNG"),  # near 9:16
        ((2048, 2048), "RGBA", "PNG"),  # square with alpha
        ((600, 400), "P", "PNG"),  # landscape palette image
    ],
)
def test_compose_returns_png_at_canvas_size(ratio, size, mode, fmt):
    img = _open(_compose(_image_bytes(size, mode, fmt), ratio))

    assert img.format == "PNG"
    assert img.size == IMAGE_SIZES[ratio]
    assert img.mode == "RGB"


def test_compose_crops_instead_of_stretching():
    # Left half red, right half blue; a 9:16 center crop keeps both colours.
    src = Image.new("RGB", (2000, 1000), "red")
    src.paste(Image.new("RGB", (1000, 1000), "blue"), (1000, 0))
    buffer = io.BytesIO()
    src.save(buffer, format="PNG")

    img = _open(_compose(buffer.getvalue(), ImageRatio.STORY_9_16))

    assert img.getpixel((10, 960)) == (255, 0, 0)
    assert img.getpixel((1070, 960)) == (0, 0, 255)


@pytest.mark.parametrize("background", [b"", b"not an image"])
def test_compose_rejects_unreadable_background(background):
    with pytest.raises(image_compose.ComposeError):
        _compose(background, ImageRatio.PORTRAIT_4_5)


@pytest.mark.parametrize("ratio", list(ImageRatio))
def test_default_background_composes_within_size_limit(ratio):
    png = _compose(svc.load_default_background(ratio), ratio)

    assert len(png) <= MAX_IMAGE_BYTES
    assert _open(png).size == IMAGE_SIZES[ratio]


# ------------------------------------------------------------------ endpoint


def _fake_gemini(monkeypatch, image: bytes):
    async def fake(prompt, *, model=None, aspect_ratio=None, timeout=None):
        return image

    monkeypatch.setattr(gemini, "generate_image", fake)


def test_endpoint_returns_posters_with_real_compositor(client, monkeypatch):
    _fake_gemini(monkeypatch, _image_bytes((928, 1152), fmt="JPEG"))

    response = client.post(
        "/generate-image",
        json={"event": EVENT, "ratios": ["4:5", "9:16"]},
        headers=HEADERS,
    )

    assert response.status_code == status.HTTP_200_OK
    for item in response.json()["images"]:
        ratio = ImageRatio(item["ratio"])
        assert item["status"] == "success"
        assert item["fallback_used"] is False
        assert (item["width"], item["height"]) == IMAGE_SIZES[ratio]
        img = _open(base64.b64decode(item["image_base64"]))
        assert img.format == "PNG"
        assert img.size == IMAGE_SIZES[ratio]


def test_endpoint_uses_default_background_when_gemini_image_is_unreadable(
    client, monkeypatch
):
    _fake_gemini(monkeypatch, b"not an image")

    response = client.post(
        "/generate-image", json={"event": EVENT, "ratios": ["9:16"]}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_200_OK
    item = response.json()["images"][0]
    assert item["status"] == "success"
    assert item["model_used"] == DEFAULT_BACKGROUND_MODEL
    assert item["fallback_used"] is True
    assert _open(base64.b64decode(item["image_base64"])).size == (1080, 1920)
