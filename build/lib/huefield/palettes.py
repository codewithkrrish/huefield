"""Curated colour palettes.

I picked these by hand, one at a time, from wallpapers I actually liked
looking at — no generated gradients, no "500 shades of grey-blue" filler.
Every palette has a background plus four or five colours that sit well
together on it. Light palettes exist too (arctic, candy, sand), because
not every wallpaper has to be dark.

Add a palette by adding one entry below. Keep the name one lowercase
word, keep the hex lowercase, and check it against the others first —
two palettes that look the same are worse than one.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from .errors import UnknownPaletteError


@dataclass(frozen=True)
class Palette:
    """One named palette: a background and the colours drawn on it."""

    name: str
    background: str
    colors: tuple[str, ...]
    blurb: str


PALETTES: dict[str, Palette] = {
    "sunset": Palette(
        name="sunset",
        background="#241239",
        colors=("#ff6b6b", "#feca57", "#ff9ff3", "#f368e0", "#ff9f43"),
        blurb="Warm dusk — coral, amber and pink over deep violet.",
    ),
    "forest": Palette(
        name="forest",
        background="#0b2818",
        colors=("#2d6a4f", "#40916c", "#74c69d", "#b7e4c7", "#d8f3dc"),
        blurb="Deep green canopy, lightening toward the leaves.",
    ),
    "ocean": Palette(
        name="ocean",
        background="#03045e",
        colors=("#0077b6", "#00b4d8", "#48cae4", "#90e0ef", "#caf0f8"),
        blurb="Midnight water up to a pale surface.",
    ),
    "ember": Palette(
        name="ember",
        background="#20090a",
        colors=("#ff5400", "#ff8500", "#ffb703", "#fb8500", "#ffd60a"),
        blurb="Fire tones — orange and gold on near-black.",
    ),
    "arctic": Palette(
        name="arctic",
        background="#eef4f7",
        colors=("#5d8aa8", "#89cff0", "#4682b4", "#7fb3d5", "#2e5f7a"),
        blurb="A light one — cold blues on pale ice.",
    ),
    "candy": Palette(
        name="candy",
        background="#fff0f3",
        colors=("#ff8fa3", "#ffb3c1", "#ffc2d1", "#c9184a", "#ff4d6d"),
        blurb="Soft pink paper with one sharp raspberry.",
    ),
    "mono": Palette(
        name="mono",
        background="#111111",
        colors=("#f5f5f5", "#d4d4d4", "#a3a3a3", "#737373", "#525252"),
        blurb="Just greys. Boring on paper, surprisingly good on a screen.",
    ),
    "neon": Palette(
        name="neon",
        background="#0a0a1a",
        colors=("#00f5d4", "#00bbf9", "#9b5de5", "#f15bb5", "#fee440"),
        blurb="Synthwave brights on dark navy.",
    ),
    "sand": Palette(
        name="sand",
        background="#faf3e3",
        colors=("#d9a441", "#b08968", "#8c6d4f", "#e6ccb2", "#6c584c"),
        blurb="Warm paper, desert tones — calm and quiet.",
    ),
    "ink": Palette(
        name="ink",
        background="#101418",
        colors=("#e8e6df", "#9aa5b1", "#5b7a99", "#c96f4a", "#7d8c6f"),
        blurb="Off-white and muted slate on charcoal.",
    ),
}


def list_palettes() -> list[Palette]:
    """All palettes, in a stable order."""
    return [PALETTES[name] for name in sorted(PALETTES)]


def get_palette(name: str) -> Palette:
    """Look a palette up by name, or raise a helpful error."""
    key = name.strip().lower()
    if key in PALETTES:
        return PALETTES[key]
    close = difflib.get_close_matches(key, PALETTES, n=1)
    hint = f" Did you mean '{close[0]}'?" if close else ""
    raise UnknownPaletteError(
        f"unknown palette '{name}'.{hint} Run `huefield palettes` to see them all."
    )


def is_light(palette: Palette) -> bool:
    """True when the background is light — some styles draw differently."""
    r = int(palette.background[1:3], 16)
    g = int(palette.background[3:5], 16)
    b = int(palette.background[5:7], 16)
    # Perceived brightness, the usual 0.299/0.587/0.114 weights.
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150
