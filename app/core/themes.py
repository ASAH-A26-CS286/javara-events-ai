"""Event theme codes and their Indonesian display labels.

The back-end sends `theme` as one of the data contract's codes (shop, eat,
learn, artisan_collab, workshop_tasting). Text a reader sees, such as the
poster eyebrow, uses the label instead; the labels match the web app's.
Any other value (free text from older events) is shown as is.
"""

THEME_LABELS: dict[str, str] = {
    "shop": "Belanja",
    "eat": "Kuliner",
    "learn": "Kelas & Belajar",
    "artisan_collab": "Kolaborasi Artisan",
    "workshop_tasting": "Workshop & Cicip",
}


def theme_label(theme: str | None) -> str | None:
    """Display label for a theme code; other text and None pass through."""
    if not theme:
        return theme
    return THEME_LABELS.get(theme.strip().casefold(), theme)
