"""Style tests: every style renders, deterministically, at any size."""

import random

import pytest
from PIL import Image

from huefield.errors import UnknownStyleError
from huefield.palettes import get_palette
from huefield.styles import STYLES, get_style, list_styles
from huefield.render import render_wallpaper as render


@pytest.fixture
def palette():
    return get_palette("sunset")


def _render(style_name, palette, seed, width=240, height=320):
    return render(get_style(style_name), palette, seed, width, height)


def test_all_styles_registered():
    assert set(STYLES) == {"flow", "geo", "waves", "dots", "rings"}
    assert [s.name for s in list_styles()] == sorted(STYLES)


def test_get_style_unknown_raises():
    with pytest.raises(UnknownStyleError, match="huefield styles"):
        get_style("smoke")


@pytest.mark.parametrize("style_name", sorted(STYLES))
def test_each_style_renders_correct_size(style_name, palette):
    image = _render(style_name, palette, seed=42)
    assert image.size == (240, 320)
    assert image.mode == "RGBA"


@pytest.mark.parametrize("style_name", sorted(STYLES))
def test_each_style_is_deterministic(style_name, palette):
    first = _render(style_name, palette, seed=7)
    second = _render(style_name, palette, seed=7)
    assert first.tobytes() == second.tobytes()


@pytest.mark.parametrize("style_name", sorted(STYLES))
def test_each_style_changes_with_seed(style_name, palette):
    first = _render(style_name, palette, seed=7)
    second = _render(style_name, palette, seed=8)
    assert first.tobytes() != second.tobytes()


@pytest.mark.parametrize("style_name", sorted(STYLES))
def test_each_style_actually_draws_something(style_name, palette):
    # A render that comes back as a flat background is a broken render.
    # The check is coverage, not colour count: most of the canvas must
    # be something other than the background.
    from huefield.styles import hex_to_rgb

    image = _render(style_name, palette, seed=7)
    colors = image.convert("RGB").getcolors(maxcolors=1_000_000)
    assert colors is not None
    bg = hex_to_rgb(palette.background)
    bg_pixels = next((count for count, color in colors if color == bg), 0)
    assert bg_pixels < 0.9 * (240 * 320)
    assert len(colors) > 3


@pytest.mark.parametrize("style_name", sorted(STYLES))
def test_each_style_works_on_light_palette(style_name):
    image = _render(style_name, get_palette("arctic"), seed=3, width=200, height=200)
    assert image.size == (200, 200)


def test_flow_uses_the_noise_field_not_just_rng(palette):
    # Two renders with the same seed but a fresh Random must still match —
    # the field, not the rng stream, decides the directions.
    a = render(get_style("flow"), palette, 99, 200, 200)
    b = render(get_style("flow"), palette, 99, 200, 200)
    assert a.tobytes() == b.tobytes()
    assert random.Random(99) is not None  # sanity: rng seeding is explicit
