"""Palette tests: every palette is valid, lookups behave, errors help."""

import re

import pytest

from huefield.errors import UnknownPaletteError
from huefield.palettes import PALETTES, get_palette, is_light, list_palettes

HEX_RE = re.compile(r"^#[0-9a-f]{6}$")


def test_every_palette_is_well_formed():
    assert len(PALETTES) >= 5
    for palette in PALETTES.values():
        assert HEX_RE.match(palette.background), palette.name
        assert len(palette.colors) >= 3, palette.name
        for color in palette.colors:
            assert HEX_RE.match(color), (palette.name, color)
        assert palette.blurb


def test_palette_names_are_unique_lowercase_words():
    for name in PALETTES:
        assert name == name.lower()
        assert " " not in name


def test_list_palettes_is_sorted_and_complete():
    listed = list_palettes()
    assert [p.name for p in listed] == sorted(PALETTES)
    assert len(listed) == len(PALETTES)


def test_get_palette_case_insensitive_and_trims():
    assert get_palette("Sunset").name == "sunset"
    assert get_palette("  ocean ").name == "ocean"


def test_get_palette_unknown_raises_with_hint():
    with pytest.raises(UnknownPaletteError, match="sunsett"):
        get_palette("sunsett")
    with pytest.raises(UnknownPaletteError, match="Did you mean 'sunset'"):
        get_palette("sunsett")


def test_get_palette_unknown_without_close_match_has_no_hint():
    with pytest.raises(UnknownPaletteError, match="huefield palettes"):
        get_palette("not-a-palette-at-all")


def test_is_light_spots_light_and_dark_backgrounds():
    assert is_light(get_palette("arctic"))
    assert is_light(get_palette("sand"))
    assert not is_light(get_palette("sunset"))
    assert not is_light(get_palette("mono"))
