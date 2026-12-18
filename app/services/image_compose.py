"""Poster compositing for promotional images.

compose() turns a generated or default background into the final poster:

1. crop/resize the background to the ratio's canvas (IMAGE_SIZES);
2. darken the areas behind the text (adaptive scrims) or, for the split
   layout, cover the bottom with a solid panel;
3. lay out the event text: logo, theme, title, date and time (WIB), venue
   and collaborator;
4. where the background right behind an element is still too busy for its
   text (the image model put a subject in the text area), lay a soft
   backdrop behind that element;
5. draw the text and encode as PNG.

Positions, sizes, colours and fonts come from layout_spec_v2.json, per
archetype and ratio; docs/poster-template-layout.md summarises it. The
event text is always drawn by this module, never by the image model, so it
cannot be misspelled.
"""

import io
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import (
    Image,
    ImageChops,
    ImageColor,
    ImageDraw,
    ImageFilter,
    ImageFont,
    ImageOps,
    ImageStat,
    UnidentifiedImageError,
)

from app.core.dates import format_date_id, format_time_id
from app.core.themes import theme_label
from app.prompts import load_json
from app.schemas.generate import IMAGE_SIZES, ImageRatio, PromoEvent

LAYOUT_FILE = "layout_spec_v2.json"

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
# Optional transparent logo per theme logo_variant (logo_white.png,
# logo_dark.png). Until one exists the wordmark is drawn as text.
LOGO_DIR = ASSETS_DIR / "logo"
LOGO_TEXT = "JAVARA"

COLLAB_PREFIX = "Bersama"

# Below the archetype's title_size_steps the title keeps shrinking down to
# this size, limited only by the zone height, so long titles still fit.
# The title is never cut; if it does not fit even here, compose() fails.
MIN_TITLE_SIZE = 32
# Smallest size meta text (date, venue, collaborator) shrinks to.
MIN_META_SIZE = 18

META_LINE_HEIGHT = 1.25

# Share of a top/bottom scrim band that fades in; the rest, on the canvas
# edge side where the text sits, is at full scrim opacity.
SCRIM_FADE = 0.45

# Text backdrop, per theme mode. The background is sampled in a halo around
# the glyphs of each text element, tile by tile, and the worst tile counts,
# so a subject under a single word is not averaged away. Light text (dark
# mode) needs a tile's brightest pixels at or below `target`, dark text
# (light mode) its darkest pixels at or above it. Both targets keep at
# least 5:1 contrast with the theme's text colour, enough for the footer
# text. Light-mode text has no drop shadow, so it is judged more strictly:
# a lower percentile catches a thin stem or leaf edge under a letter.
TEXT_BACKDROP = {
    "dark": {"percentile": 90, "target": 100},
    "light": {"percentile": 3, "target": 215},
}
# Distance around the glyphs that is sampled.
BACKDROP_HALO = 6
BACKDROP_TILE = 128
# Tiles with fewer sampled pixels (a glyph's edge) are not judged.
BACKDROP_TILE_MIN_PIXELS = 400
# The backdrop is a blurred rectangle this much larger than the element.
BACKDROP_PAD = 32
BACKDROP_BLUR = 22
BACKDROP_ALPHA_MAX = 0.82
# Below this the backdrop would not be visible; skip it.
BACKDROP_ALPHA_MIN = 0.06


class ComposeError(Exception):
    """The background could not be turned into a poster (e.g. unreadable image)."""


# ------------------------------------------------------------------ background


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


# ---------------------------------------------------------------------- scrims


def _smoothstep(t: float) -> float:
    return t * t * (3 - 2 * t)


def scrim_alpha(luminance: float, scrim: dict, threshold: float) -> float:
    """Scrim opacity for the mean luminance (0-255) behind the text.

    Dark areas get alpha_min; the brighter the area, the denser the scrim,
    reaching alpha_max at the archetype's local_luminance_threshold.
    """
    t = min(max(luminance / threshold, 0.0), 1.0)
    return scrim["alpha_min"] + t * (scrim["alpha_max"] - scrim["alpha_min"])


def _mean_luminance(img: Image.Image, box: list[int]) -> float:
    return ImageStat.Stat(img.convert("L").crop(tuple(box))).mean[0]


def _linear_mask(size: tuple[int, int], scrim: dict, alpha: float) -> Image.Image:
    """Full-canvas mask over the scrim's band: solid on the canvas-edge side,
    then an ease-in-out fade over the inner part of the band (SCRIM_FADE)."""
    width, height = size
    y, h = scrim["y"], scrim["h"]
    peak = round(alpha * 255)
    fade = SCRIM_FADE * (h - 1)
    column = Image.new("L", (1, h))
    for row in range(h):
        # Distance from the band's inner edge: "top" fades out downwards,
        # "bottom" fades out upwards.
        depth = (h - 1 - row) if scrim["type"] == "top" else row
        t = min(depth / fade, 1.0)
        column.putpixel((0, row), round(peak * _smoothstep(t)))
    mask = Image.new("L", size, 0)
    mask.paste(column.resize((width, h)), (0, y))
    return mask


# Image.radial_gradient value at the middle of a tile edge, i.e. at the
# radius (about 128 * sqrt 2); only the corners reach 255.
_RADIAL_EDGE = Image.radial_gradient("L").getpixel((128, 0))


def _radial_mask(size: tuple[int, int], scrim: dict, alpha: float) -> Image.Image:
    """Full-canvas mask: densest at the centre, fading out to 0 at the radius."""
    radius = scrim["radius"]
    peak = alpha * 255
    # Fade to 0 at the radius, not at the tile corners, so the square tile
    # leaves no visible edge.
    lut = [
        round(peak * _smoothstep(max(0.0, 1 - v / _RADIAL_EDGE))) for v in range(256)
    ]
    blob = Image.radial_gradient("L").point(lut).resize((2 * radius, 2 * radius))
    mask = Image.new("L", size, 0)
    mask.paste(blob, (scrim["cx"] - radius, scrim["cy"] - radius))
    return mask


def apply_scrims(poster: Image.Image, scrims: list[dict], color: str, threshold: float):
    """Darken the text areas in place, each scrim sized to its own background."""
    if not scrims:
        return
    mask = Image.new("L", poster.size, 0)
    for scrim in scrims:
        alpha = scrim_alpha(
            _mean_luminance(poster, scrim["sample_box"]), scrim, threshold
        )
        make = _radial_mask if scrim["type"] == "radial" else _linear_mask
        mask = ImageChops.lighter(mask, make(poster.size, scrim, alpha))
    poster.paste(Image.new("RGB", poster.size, color), (0, 0), mask)


def _percentile(values: list[int], q: float) -> int:
    """q-th percentile (0-100) of a 256-bin histogram."""
    total = sum(values)
    if total == 0:
        return 0
    rank = q / 100 * total
    seen = 0
    for level, count in enumerate(values):
        seen += count
        if seen >= rank:
            return level
    return 255


def _expand(box: tuple[int, int, int, int], by: int, size: tuple[int, int]):
    left, top, right, bottom = box
    return (
        max(left - by, 0),
        max(top - by, 0),
        min(right + by, size[0]),
        min(bottom + by, size[1]),
    )


def glyph_background_levels(
    gray: Image.Image, glyphs: Image.Image, box: tuple, percentile: float
) -> list[int]:
    """Per tile, the luminance percentile of the background in a halo
    around the glyphs."""
    region = _expand(box, BACKDROP_HALO * 2, gray.size)
    halo = (
        glyphs.crop(region)
        .filter(ImageFilter.BoxBlur(BACKDROP_HALO))
        .point(lambda v: 255 if v > 0 else 0)
    )
    background = gray.crop(region)
    levels = []
    for top in range(0, halo.height, BACKDROP_TILE):
        for left in range(0, halo.width, BACKDROP_TILE):
            tile = (left, top, left + BACKDROP_TILE, top + BACKDROP_TILE)
            counts = background.crop(tile).histogram(mask=halo.crop(tile))
            if sum(counts) >= BACKDROP_TILE_MIN_PIXELS:
                levels.append(_percentile(counts, percentile))
    return levels


def backdrop_alpha(level: int, backdrop_luminance: int, rule: dict) -> float:
    """Opacity that moves `level` to the rule's target; 0 if already there."""
    target = rule["target"]
    if (level - target) * (target - backdrop_luminance) <= 0:
        return 0.0  # already on the readable side of the target
    alpha = (level - target) / (level - backdrop_luminance)
    return min(alpha, BACKDROP_ALPHA_MAX)


def apply_text_backdrops(
    poster: Image.Image, elements: list[Image.Image], theme: dict
) -> None:
    """Soften the background in place behind each text element that needs it.

    `elements` are the elements' text layers (RGBA, canvas-sized). Each is
    checked on its own, so a busy spot under one element does not dim the
    whole poster.
    """
    rule = TEXT_BACKDROP[theme["mode"]]
    color = theme["scrim_color"] if theme["mode"] == "dark" else theme["panel_bg"]
    color = color or ("#000000" if theme["mode"] == "dark" else "#FFFFFF")
    color_luminance = ImageColor.getcolor(color, "L")
    gray = poster.convert("L")
    mask = Image.new("L", poster.size, 0)
    for layer in elements:
        glyphs = layer.getchannel("A")
        box = glyphs.getbbox()
        if box is None:
            continue
        levels = glyph_background_levels(gray, glyphs, box, rule["percentile"])
        alpha = max(
            (backdrop_alpha(level, color_luminance, rule) for level in levels),
            default=0.0,
        )
        if alpha < BACKDROP_ALPHA_MIN:
            continue
        # Blur only around the element, like the drop shadow.
        region = _expand(box, BACKDROP_PAD + 3 * BACKDROP_BLUR, poster.size)
        rect = _expand(box, BACKDROP_PAD, poster.size)
        local = Image.new("L", (region[2] - region[0], region[3] - region[1]), 0)
        ImageDraw.Draw(local).rectangle(
            (
                rect[0] - region[0],
                rect[1] - region[1],
                rect[2] - region[0],
                rect[3] - region[1],
            ),
            fill=round(alpha * 255),
        )
        local = local.filter(ImageFilter.GaussianBlur(BACKDROP_BLUR))
        mask.paste(ImageChops.lighter(mask.crop(region), local), region[:2])
    if mask.getbbox() is not None:
        poster.paste(Image.new("RGB", poster.size, color), (0, 0), mask)


def apply_panel(poster: Image.Image, panel: dict, color: str):
    """Solid panel from panel.y to the bottom with a gently arched top edge."""
    width, height = poster.size
    y, arch = panel["y"], panel["arch_height"]
    scale = 4  # supersample so the arch edge is smooth
    mask = Image.new("L", (width * scale, (height - y) * scale), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse(
        (-width * scale // 4, 0, width * scale * 5 // 4, 4 * arch * scale), fill=255
    )
    draw.rectangle((0, 2 * arch * scale, width * scale, mask.height), fill=255)
    mask = mask.resize((width, height - y), Image.Resampling.LANCZOS)
    poster.paste(color, (0, y, width, height), mask)


# ------------------------------------------------------------------------ text


@lru_cache(maxsize=128)
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    # BASIC layout everywhere: whether Pillow finds libraqm depends on the
    # machine, and raqm measures text slightly differently, so line breaks
    # and positions would differ between laptops, CI and Cloud Run.
    return ImageFont.truetype(
        str(FONTS_DIR / name), size, layout_engine=ImageFont.Layout.BASIC
    )


def wrap(text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str] | None:
    """Greedy word wrap; None if a single word is wider than `width`."""
    lines: list[str] = []
    for word in text.split():
        if font.getlength(word) > width:
            return None
        if lines and font.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def balance(text: str, font: ImageFont.FreeTypeFont, lines: list[str]) -> list[str]:
    """Re-wrap into the same number of lines with lengths as even as possible,
    so a title does not end with one short word on its own line."""
    if len(lines) < 2:
        return lines
    narrowest = max(font.getlength(word) for word in text.split())
    # Round up: widths are fractional, and a width below the widest line
    # would push a word onto an extra line.
    low = math.floor(narrowest)
    high = math.ceil(max(font.getlength(line) for line in lines))
    # Wrapping narrower never gives fewer lines, so the narrowest width that
    # keeps the line count is found by bisection.
    while low < high:
        mid = (low + high) // 2
        candidate = wrap(text, font, mid)
        if candidate is not None and len(candidate) <= len(lines):
            high = mid
        else:
            low = mid + 1
    balanced = wrap(text, font, high)
    if balanced is None or len(balanced) > len(lines):
        return lines  # never trade the fitted line count for balance
    return balanced


def block_height(lines: int, size: int, line_height: float) -> float:
    """Height of a text block: full leading between lines, none after the last."""
    return (lines - 1) * size * line_height + size


@dataclass(frozen=True)
class TextBlock:
    lines: list[str]
    font: ImageFont.FreeTypeFont
    size: int
    line_height: float

    @property
    def height(self) -> float:
        return block_height(len(self.lines), self.size, self.line_height)


def fit_text(
    text: str,
    font_name: str,
    sizes: list[int],
    width: int,
    max_height: float,
    max_lines: int | None,
    line_height: float,
) -> TextBlock | None:
    """Largest size in `sizes` at which `text` wraps within the limits."""
    for size in sizes:
        font = _font(font_name, size)
        lines = wrap(text, font, width)
        if lines is None:
            continue
        if max_lines is not None and len(lines) > max_lines:
            continue
        if block_height(len(lines), size, line_height) <= max_height:
            return TextBlock(lines, font, size, line_height)
    return None


def fit_title(
    title: str, zone: dict, font_name: str, rules: dict, overflow_h: int
) -> tuple[TextBlock, int]:
    """Fit the title; return the block and the height it was fitted into.

    First the archetype's size steps and line limit within the title zone.
    If none fits, smaller sizes with no line limit within `overflow_h`, the
    title zone extended over the (unused) subtitle zone. The title is never
    cut: if it still does not fit, ComposeError.
    """
    steps = rules["title_size_steps"]
    line_height = rules["title_line_height"]
    block = fit_text(
        title,
        font_name,
        steps,
        zone["w"],
        zone["h"],
        rules["title_max_lines"],
        line_height,
    )
    area_h = zone["h"]
    if block is None:
        smaller = list(range(min(steps) - 4, MIN_TITLE_SIZE - 1, -4))
        block = fit_text(
            title, font_name, smaller, zone["w"], overflow_h, None, line_height
        )
        area_h = overflow_h
    if block is None:
        raise ComposeError("event title does not fit the title zone")
    lines = balance(title, block.font, block.lines)
    return TextBlock(lines, block.font, block.size, line_height), area_h


def fit_meta(
    text: str, font_name: str, size: int, width: int, max_height: float, max_lines: int
) -> TextBlock | None:
    sizes = list(range(size, MIN_META_SIZE - 1, -1))
    return fit_text(
        text, font_name, sizes, width, max_height, max_lines, META_LINE_HEIGHT
    )


def _line_x(x: int, w: int, line_width: float, align: str) -> float:
    if align == "center":
        return x + (w - line_width) / 2
    if align == "right":
        return x + w - line_width
    return x


def draw_block(
    draw: ImageDraw.ImageDraw,
    block: TextBlock,
    x: int,
    y: float,
    w: int,
    align: str,
    fill: str,
) -> float:
    """Draw the block with its first line's top at y; return the bottom y."""
    for i, line in enumerate(block.lines):
        top = y + i * block.size * block.line_height
        left = _line_x(x, w, block.font.getlength(line), align)
        # Anchor "ls" (left, baseline) with the baseline one em below the top
        # keeps cap heights aligned however the font's ascent is defined.
        draw.text(
            (left, top + block.size * 0.82),
            line,
            font=block.font,
            fill=fill,
            anchor="ls",
        )
    return y + block.height


def draw_tracked(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    zone: dict,
    tracking: float,
    fill: str,
):
    """One line of letter-spaced text, centred vertically in the zone."""
    advances = [font.getlength(ch) for ch in text]
    total = sum(advances) + tracking * (len(text) - 1)
    left = _line_x(zone["x"], zone["w"], total, zone["align"])
    baseline = zone["y"] + (zone["h"] + font.size * 0.72) / 2
    for ch, advance in zip(text, advances, strict=True):
        draw.text((left, baseline), ch, font=font, fill=fill, anchor="ls")
        left += advance + tracking


def _tracked_size(text: str, size: int, font_name: str, width: int, tracking: float):
    """Largest size <= `size` at which the letter-spaced text fits `width`."""
    for candidate in range(size, MIN_META_SIZE - 1, -1):
        font = _font(font_name, candidate)
        total = font.getlength(text) + tracking * (len(text) - 1)
        if total <= width:
            return font
    return None


# ---------------------------------------------------------------------- layout


@dataclass(frozen=True)
class Layout:
    canvas: dict
    theme: dict
    rules: dict
    zones: dict


def get_layout(archetype: str, ratio: ImageRatio) -> Layout:
    spec = load_json(LAYOUT_FILE)
    arch = spec["archetypes"][archetype]
    return Layout(
        canvas=spec["canvases"][ratio.value],
        theme=spec["themes"][arch["default_theme"]],
        rules=arch["pillow_rules"],
        zones=arch["zones"][ratio.value],
    )


def _logo_image(variant: str) -> Image.Image | None:
    path = LOGO_DIR / f"logo_{variant}.png"
    if not path.is_file():
        return None
    with Image.open(path) as img:
        return img.convert("RGBA")


def draw_logo(text_layer: Image.Image, draw: ImageDraw.ImageDraw, layout: Layout):
    zone = layout.zones["logo_lockup"]
    theme = layout.theme
    logo = _logo_image(theme["logo_variant"])
    if logo is not None:
        logo.thumbnail((zone["w"], zone["h"]), Image.Resampling.LANCZOS)
        left = round(_line_x(zone["x"], zone["w"], logo.width, zone["align"]))
        top = zone["y"] + (zone["h"] - logo.height) // 2
        text_layer.alpha_composite(logo, (left, top))
        return
    font = _font(theme["fonts"]["logo_fallback"], round(zone["h"] * 0.62))
    draw_tracked(draw, LOGO_TEXT, font, zone, font.size * 0.22, theme["text_primary"])


def draw_eyebrow(draw: ImageDraw.ImageDraw, layout: Layout, theme_text: str | None):
    zone = layout.zones.get("eyebrow")
    if zone is None or not theme_text:
        return
    text = theme_label(theme_text).upper()
    font_name = layout.theme["fonts"]["eyebrow"]
    font = _tracked_size(text, zone["size"], font_name, zone["w"], zone["tracking"])
    if font is None:
        return  # optional zone: skipped rather than squeezed unreadably small
    draw_tracked(draw, text, font, zone, zone["tracking"], layout.theme["accent"])


def draw_title(draw: ImageDraw.ImageDraw, layout: Layout, title: str):
    zone = layout.zones["title"]
    subtitle = layout.zones["subtitle"]
    overflow_h = subtitle["y"] + subtitle["h"] - zone["y"]
    block, area_h = fit_title(
        title.upper(), zone, layout.theme["fonts"]["title"], layout.rules, overflow_h
    )
    # Centre the block vertically in its area so short titles do not leave a
    # gap above the next element.
    top = zone["y"] + (area_h - block.height) / 2
    draw_block(
        draw,
        block,
        zone["x"],
        top,
        zone["w"],
        zone["align"],
        layout.theme["text_primary"],
    )


def _gap(block: TextBlock) -> float:
    """Space between stacked meta blocks: the leading after the last line."""
    return block.size * (META_LINE_HEIGHT - 1)


def draw_footer_left(draw: ImageDraw.ImageDraw, layout: Layout, event: PromoEvent):
    """Date, start time in WIB, and venue, stacked."""
    zone = layout.zones["footer_left"]
    theme, fonts = layout.theme, layout.theme["fonts"]
    x, w, h, align = zone["x"], zone["w"], zone["h"], zone["align"]

    date_text = format_date_id(event.scheduled_at)
    time_text = f"{format_time_id(event.scheduled_at)} WIB"
    date = fit_meta(date_text, fonts["meta_bold"], zone["date_size"], w, h, 1)
    time = fit_meta(time_text, fonts["meta_bold"], zone["loc_size"], w, h, 1)
    if date is None or time is None:
        raise ComposeError("event date does not fit the footer")
    used = date.height + _gap(date) + time.height + _gap(time)
    venue = fit_meta(
        event.location_name, fonts["meta_regular"], zone["loc_size"], w, h - used, 2
    )
    if venue is None:
        raise ComposeError("event venue does not fit the footer")

    y = draw_block(draw, date, x, zone["y"], w, align, theme["text_primary"])
    y = draw_block(draw, time, x, y + _gap(date), w, align, theme["accent"])
    draw_block(draw, venue, x, y + _gap(time), w, align, theme["text_secondary"])


def draw_footer_right(
    draw: ImageDraw.ImageDraw, layout: Layout, collaborator: str | None
):
    """'Bersama' and the collaborator name, right-aligned; skipped if none."""
    if not collaborator:
        return
    zone = layout.zones["footer_right"]
    theme, fonts = layout.theme, layout.theme["fonts"]
    h, align = zone["h"], zone["align"]
    # Keep clear of the like/share buttons on the right of vertical stories.
    x = zone["x"]
    w = zone["w"] - layout.canvas["reels_right_inset"]

    prefix = fit_meta(
        COLLAB_PREFIX, fonts["meta_regular"], zone["prefix_size"], w, h, 1
    )
    if prefix is None:
        raise ComposeError("collaborator label does not fit the footer")
    used = prefix.height + _gap(prefix)
    name = fit_meta(
        collaborator, fonts["collab_name"], zone["name_size"], w, h - used, 2
    )
    if name is None:
        raise ComposeError("collaborator name does not fit the footer")

    y = draw_block(draw, prefix, x, zone["y"], w, align, theme["text_secondary"])
    draw_block(draw, name, x, y + _gap(prefix), w, align, theme["accent"])


def drop_shadow(text_layer: Image.Image, shadow: dict) -> Image.Image | None:
    """Soft black shadow of the text layer, or None if the archetype has none."""
    if not shadow["enabled"]:
        return None
    bbox = text_layer.getbbox()
    if bbox is None:
        return None
    alpha = text_layer.getchannel("A").point(lambda v: round(v * shadow["opacity"]))
    dx, dy = shadow["offset"]
    shifted = Image.new("L", text_layer.size, 0)
    shifted.paste(alpha, (dx, dy))
    # Blur only around the text: a full-canvas blur is most of the time budget.
    pad = shadow["blur"] * 3
    left, top, right, bottom = bbox
    box = (
        max(left + min(dx, 0) - pad, 0),
        max(top + min(dy, 0) - pad, 0),
        min(right + max(dx, 0) + pad, text_layer.width),
        min(bottom + max(dy, 0) + pad, text_layer.height),
    )
    blurred = shifted.crop(box).filter(ImageFilter.GaussianBlur(shadow["blur"]))
    mask = Image.new("L", text_layer.size, 0)
    mask.paste(blurred, box[:2])
    layer = Image.new("RGBA", text_layer.size, (0, 0, 0, 0))
    layer.putalpha(mask)
    return layer


def draw_text_layer(
    poster: Image.Image, event: PromoEvent, layout: Layout
) -> Image.Image:
    """Return the poster with backdrop, text and shadow composited on top."""
    theme, zones, rules = layout.theme, layout.zones, layout.rules
    if "panel" in zones:
        apply_panel(poster, zones["panel"], theme["panel_bg"])
    if rules["adaptive_scrim"] and theme["scrim_color"]:
        apply_scrims(
            poster,
            zones["scrims"],
            theme["scrim_color"],
            rules["local_luminance_threshold"],
        )

    painters = (
        lambda layer, draw: draw_logo(layer, draw, layout),
        lambda layer, draw: draw_eyebrow(draw, layout, event.theme),
        lambda layer, draw: draw_title(draw, layout, event.title),
        lambda layer, draw: draw_footer_left(draw, layout, event),
        lambda layer, draw: draw_footer_right(draw, layout, event.collaborator),
    )
    # One layer per element, so each gets its own backdrop check.
    elements = []
    for paint in painters:
        layer = Image.new("RGBA", poster.size, (0, 0, 0, 0))
        paint(layer, ImageDraw.Draw(layer))
        elements.append(layer)
    apply_text_backdrops(poster, elements, theme)

    text_layer = Image.new("RGBA", poster.size, (0, 0, 0, 0))
    for layer in elements:
        text_layer.alpha_composite(layer)

    result = poster.convert("RGBA")
    shadow = drop_shadow(text_layer, rules["drop_shadow"])
    if shadow is not None:
        result.alpha_composite(shadow)
    result.alpha_composite(text_layer)
    return result.convert("RGB")


# --------------------------------------------------------------------- compose


def compose(
    background: bytes, event: PromoEvent, ratio: ImageRatio, archetype: str
) -> bytes:
    """Return the final PNG bytes at IMAGE_SIZES[ratio].

    Runs in a worker thread, so it may block. Raise ComposeError (or any
    exception) on failure; the caller retries once with the default
    background before reporting the ratio as failed.
    """
    poster = fit_to_canvas(background, ratio)
    poster = draw_text_layer(poster, event, get_layout(archetype, ratio))
    return encode_png(poster)
