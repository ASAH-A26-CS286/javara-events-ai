"""Poster compositing: canvas fit, PNG encoding, event text layer, and the endpoint with the real compositor."""

import base64
import io

import pytest
from fastapi import status
from PIL import Image, ImageFont

from app.core.themes import theme_label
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


# ------------------------------------------------------------------ text layer

ARCHETYPES = list(
    svc.load_json(image_compose.LAYOUT_FILE)["archetypes"]
)  # every archetype the router can pick


def _solid(size, color) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def _zone_changed(png: bytes, background: bytes, ratio, zone: dict) -> bool:
    box = (zone["x"], zone["y"], zone["x"] + zone["w"], zone["y"] + zone["h"])
    poster = _open(png).crop(box)
    plain = image_compose.fit_to_canvas(background, ratio).crop(box)
    return poster.tobytes() != plain.tobytes()


@pytest.mark.parametrize("ratio", list(ImageRatio))
@pytest.mark.parametrize("archetype", ARCHETYPES)
def test_every_archetype_draws_event_text_in_its_zones(archetype, ratio):
    background = _solid(IMAGE_SIZES[ratio], "#808080")
    png = image_compose.compose(background, PromoEvent(**EVENT), ratio, archetype)
    zones = image_compose.get_layout(archetype, ratio).zones

    assert _open(png).size == IMAGE_SIZES[ratio]
    for name in ("logo_lockup", "eyebrow", "title", "footer_left", "footer_right"):
        assert _zone_changed(png, background, ratio, zones[name]), name


def test_title_uses_largest_step_that_fits():
    layout = image_compose.get_layout(svc.DEFAULT_ARCHETYPE, ImageRatio.PORTRAIT_4_5)
    font = layout.theme["fonts"]["title"]

    zone = layout.zones["title"]
    short, _ = image_compose.fit_title("PASAR", zone, font, layout.rules, zone["h"])
    long, _ = image_compose.fit_title(
        EVENT["title"].upper(), zone, font, layout.rules, zone["h"]
    )

    assert short.size == layout.rules["title_size_steps"][0]
    assert short.lines == ["PASAR"]
    assert long.size < short.size
    assert len(long.lines) <= layout.rules["title_max_lines"]
    assert long.height <= layout.zones["title"]["h"]


@pytest.mark.parametrize("archetype", ARCHETYPES)
def test_longest_allowed_title_still_fits_without_cutting(archetype):
    words = ("Festival Pangan Lokal Nusantara Bersama Petani Komunitas " * 4).split()
    title = " ".join(words)[:200].rsplit(" ", 1)[0]  # the BE caps titles at 200
    layout = image_compose.get_layout(archetype, ImageRatio.PORTRAIT_4_5)
    zone, subtitle = layout.zones["title"], layout.zones["subtitle"]
    overflow_h = subtitle["y"] + subtitle["h"] - zone["y"]

    block, area_h = image_compose.fit_title(
        title.upper(), zone, layout.theme["fonts"]["title"], layout.rules, overflow_h
    )

    assert " ".join(block.lines) == title.upper()
    assert block.height <= area_h <= overflow_h
    # Shallow title zones (botanical, split panel) need the subtitle space;
    # the whole poster must compose too.
    event = PromoEvent(**{**EVENT, "title": title})
    image_compose.compose(
        _solid((1080, 1350), "#808080"), event, ImageRatio.PORTRAIT_4_5, archetype
    )


def test_title_that_cannot_fit_raises_compose_error():
    event = PromoEvent(**{**EVENT, "title": "W" * 120})

    with pytest.raises(image_compose.ComposeError):
        image_compose.compose(
            _solid((1080, 1350), "black"),
            event,
            ImageRatio.PORTRAIT_4_5,
            svc.DEFAULT_ARCHETYPE,
        )


def test_optional_theme_and_collaborator_leave_their_zones_empty():
    ratio = ImageRatio.PORTRAIT_4_5
    # Split panel: the eyebrow and footers sit on a solid panel, no scrim noise.
    archetype = "V4_SPLIT_PANEL"
    event = PromoEvent(**{**EVENT, "theme": None, "collaborator": None})
    background = _solid(IMAGE_SIZES[ratio], "#808080")
    png = image_compose.compose(background, event, ratio, archetype)
    zones = image_compose.get_layout(archetype, ratio).zones
    panel_only = _open(
        image_compose.encode_png(
            _with_panel(image_compose.fit_to_canvas(background, ratio), zones)
        )
    )

    for name in ("eyebrow", "footer_right"):
        z = zones[name]
        box = (z["x"], z["y"], z["x"] + z["w"], z["y"] + z["h"])
        assert _open(png).crop(box).tobytes() == panel_only.crop(box).tobytes(), name


def _with_panel(img, zones):
    layout = image_compose.get_layout("V4_SPLIT_PANEL", ImageRatio.PORTRAIT_4_5)
    image_compose.apply_panel(img, zones["panel"], layout.theme["panel_bg"])
    return img


def test_story_footer_right_keeps_clear_of_the_reels_inset():
    ratio = ImageRatio.STORY_9_16
    layout = image_compose.get_layout(svc.DEFAULT_ARCHETYPE, ratio)
    zone = layout.zones["footer_right"]
    inset = layout.canvas["reels_right_inset"]
    background = _solid(IMAGE_SIZES[ratio], "black")
    png = image_compose.compose(
        background, PromoEvent(**EVENT), ratio, svc.DEFAULT_ARCHETYPE
    )
    right = zone["x"] + zone["w"]
    # +2: the anti-aliased edge pixel of the last glyph may touch the boundary.
    strip = (right - inset + 2, zone["y"], right, zone["y"] + zone["h"])

    poster = _open(png).crop(strip)
    # Only scrim (uniform per row on a solid background) may be there, no text.
    for y in range(poster.height):
        row = {poster.getpixel((x, y)) for x in range(poster.width)}
        assert len(row) == 1


@pytest.mark.parametrize(
    ("luminance", "expected"), [(0, "alpha_min"), (255, "alpha_max")]
)
def test_scrim_gets_denser_on_brighter_backgrounds(luminance, expected):
    scrim = {"alpha_min": 0.45, "alpha_max": 0.78}

    assert image_compose.scrim_alpha(luminance, scrim, 120) == scrim[expected]


def test_brighter_background_gets_darker_text_area():
    ratio = ImageRatio.PORTRAIT_4_5
    event = PromoEvent(**{**EVENT, "theme": None})

    def top_corner(color):
        png = image_compose.compose(
            _solid(IMAGE_SIZES[ratio], color), event, ratio, svc.DEFAULT_ARCHETYPE
        )
        return _open(png).getpixel((5, 5))  # inside the top scrim, no text

    dark_bg, bright_bg = top_corner((60, 60, 60)), top_corner((240, 240, 240))
    # Relative darkening (poster / background) is stronger on the bright one.
    assert bright_bg[0] / 240 < dark_bg[0] / 60


def test_logo_png_replaces_the_text_wordmark(tmp_path, monkeypatch):
    ratio = ImageRatio.PORTRAIT_4_5
    layout = image_compose.get_layout(svc.DEFAULT_ARCHETYPE, ratio)
    logo = Image.new("RGBA", (400, 100), (255, 0, 0, 255))
    logo.save(tmp_path / f"logo_{layout.theme['logo_variant']}.png")
    monkeypatch.setattr(image_compose, "LOGO_DIR", tmp_path)

    png = _compose(_solid(IMAGE_SIZES[ratio], "black"), ratio)

    zone = layout.zones["logo_lockup"]
    centre = (zone["x"] + zone["w"] // 2, zone["y"] + zone["h"] // 2)
    assert _open(png).getpixel(centre) == (255, 0, 0)


# ----------------------------------------------------------- theme and title


@pytest.mark.parametrize(
    ("theme", "label"),
    [
        ("workshop_tasting", "Workshop & Cicip"),
        ("artisan_collab", "Kolaborasi Artisan"),
        ("LEARN", "Kelas & Belajar"),
        ("Kuliner & Fermentasi", "Kuliner & Fermentasi"),  # free text as is
        (None, None),
    ],
)
def test_theme_code_is_shown_as_its_label(theme, label):
    assert theme_label(theme) == label


def test_eyebrow_draws_the_theme_label_not_the_code():
    ratio = ImageRatio.PORTRAIT_4_5
    background = _solid(IMAGE_SIZES[ratio], "black")

    def eyebrow(theme):
        event = PromoEvent(**{**EVENT, "theme": theme})
        png = image_compose.compose(background, event, ratio, svc.DEFAULT_ARCHETYPE)
        z = image_compose.get_layout(svc.DEFAULT_ARCHETYPE, ratio).zones["eyebrow"]
        return _open(png).crop((z["x"], z["y"], z["x"] + z["w"], z["y"] + z["h"]))

    assert (
        eyebrow("workshop_tasting").tobytes() == eyebrow("Workshop & Cicip").tobytes()
    )


def test_title_lines_are_balanced():
    layout = image_compose.get_layout("V3_BOTANICAL_LIGHT", ImageRatio.PORTRAIT_4_5)
    zone, subtitle = layout.zones["title"], layout.zones["subtitle"]
    title = "PASAR PETANI ORGANIK AKHIR PEKAN"
    font = layout.theme["fonts"]["title"]

    block, _ = image_compose.fit_title(
        title, zone, font, layout.rules, subtitle["y"] + subtitle["h"] - zone["y"]
    )
    greedy = image_compose.wrap(title, block.font, zone["w"])

    assert " ".join(block.lines) == title
    assert len(block.lines) == len(greedy) == 2
    assert greedy[-1] == "PEKAN"  # what greedy wrapping alone leaves behind
    assert all(len(line.split()) > 1 for line in block.lines)


# ------------------------------------------------------------- text backdrop


def _element(box) -> Image.Image:
    """Text layer of one element whose 'glyphs' fill `box`."""
    layer = Image.new("RGBA", (1080, 1350), (0, 0, 0, 0))
    layer.paste((255, 255, 255, 255), box)
    return layer


GLYPHS = (300, 200, 780, 280)
BESIDE_GLYPHS = (290, 240)  # inside the backdrop, outside the glyphs


@pytest.mark.parametrize(
    ("mode", "plain", "busy"),
    [
        ("dark", (20, 20, 20), (235, 235, 235)),  # light text, bright subject
        ("light", (250, 244, 230), (60, 90, 50)),  # dark text, dark leaves
    ],
)
def test_busy_background_behind_text_gets_a_backdrop(mode, plain, busy):
    theme = {
        "dark": image_compose.get_layout(
            svc.DEFAULT_ARCHETYPE, ImageRatio.PORTRAIT_4_5
        ),
        "light": image_compose.get_layout(
            "V3_BOTANICAL_LIGHT", ImageRatio.PORTRAIT_4_5
        ),
    }[mode].theme
    # A subject reaching into the lower part of the text only.
    poster = Image.new("RGB", (1080, 1350), plain)
    poster.paste(busy, (0, 250, 1080, 400))
    clean = Image.new("RGB", (1080, 1350), plain)

    image_compose.apply_text_backdrops(poster, [_element(GLYPHS)], theme)
    image_compose.apply_text_backdrops(clean, [_element(GLYPHS)], theme)

    softened = poster.getpixel((BESIDE_GLYPHS[0], 260))
    if mode == "dark":
        assert softened[0] < busy[0] - 80
    else:
        assert softened[0] > busy[0] + 80
    # A background that already contrasts with the text is left alone.
    assert clean.tobytes() == Image.new("RGB", (1080, 1350), plain).tobytes()


def test_backdrop_stays_around_its_element():
    theme = image_compose.get_layout(
        svc.DEFAULT_ARCHETYPE, ImageRatio.PORTRAIT_4_5
    ).theme
    poster = Image.new("RGB", (1080, 1350), (235, 235, 235))

    image_compose.apply_text_backdrops(poster, [_element(GLYPHS)], theme)

    assert poster.getpixel(BESIDE_GLYPHS)[0] < 180
    assert poster.getpixel((540, 1200)) == (235, 235, 235)  # far below


def test_backdrop_alpha_reaches_the_target_and_is_capped():
    rule = image_compose.TEXT_BACKDROP["dark"]
    alpha = image_compose.backdrop_alpha(200, 0, rule)

    assert (1 - alpha) * 200 == pytest.approx(rule["target"])
    assert image_compose.backdrop_alpha(rule["target"], 0, rule) == 0.0
    assert (
        image_compose.backdrop_alpha(255, 0, {"target": 10})
        == image_compose.BACKDROP_ALPHA_MAX
    )


def test_radial_scrim_fades_out_before_its_square_edge():
    scrim = {"type": "radial", "cx": 540, "cy": 600, "radius": 300}
    mask = image_compose._radial_mask((1080, 1350), scrim, 0.6)

    assert mask.getpixel((540, 600)) > 140  # dense at the centre
    assert mask.getpixel((540, 301)) == 0  # top of the circle
    assert mask.getpixel((241, 600)) == 0  # left of the circle


class _FractionalFont:
    """Stand-in font whose text widths are never whole pixels."""

    def getlength(self, text: str) -> float:
        return len(text) * 10.6


@pytest.mark.parametrize(
    "title",
    [
        "WORKSHOP FERMENTASI PANGAN NUSANTARA",
        "PASAR PETANI ORGANIK AKHIR PEKAN",
        "A BB CCC DDDD EEEEE FFFFFF",
    ],
)
@pytest.mark.parametrize("width", [120, 200, 333, 500])
def test_balance_never_adds_a_line(title, width):
    font = _FractionalFont()
    greedy = image_compose.wrap(title, font, width)
    if greedy is None:
        pytest.skip("a word is wider than the zone")

    balanced = image_compose.balance(title, font, greedy)

    assert len(balanced) == len(greedy)
    assert " ".join(balanced) == title


def test_fonts_use_the_same_layout_engine_everywhere():
    font = image_compose._font("NotoSerif-Bold.ttf", 40)
    assert font.layout_engine == ImageFont.Layout.BASIC
