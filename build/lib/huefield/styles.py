"""The five drawing styles.

Each renderer takes an RGBA canvas already filled with the palette
background, plus the palette, the seed and a ``random.Random`` seeded
from it, and draws on top. They all share two rules:

- Deterministic: same seed, same pixels. ``rng`` is the only source of
  randomness and it is always seeded from the render seed.
- No input is ever read from disk here — renderers only draw.

If you add a style, register it in STYLES and write one test that checks
it renders deterministically at a small size.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

from PIL import Image, ImageDraw

from .errors import UnknownStyleError
from .noise import NoiseField, sample_angle
from .palettes import Palette

# A flow-field particle count scales with canvas area, but it has to stop
# somewhere — past ~2600 particles a desktop wallpaper just gets muddy,
# and the render time stops being fun.
MAX_FLOW_PARTICLES = 2600
FLOW_STEPS = 55


@dataclass(frozen=True)
class Style:
    """One named style: its renderer and a one-line description."""

    name: str
    blurb: str
    render: Callable[[Image.Image, Palette, int, random.Random], None]


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """'#ff6b6b' -> (255, 107, 107). Assumes the palette already validated it."""
    return (
        int(hex_color[1:3], 16),
        int(hex_color[3:5], 16),
        int(hex_color[5:7], 16),
    )


def hex_to_rgba(hex_color: str, alpha: int) -> tuple[int, int, int, int]:
    """Hex colour plus an alpha channel, for drawing on an overlay."""
    r, g, b = hex_to_rgb(hex_color)
    return (r, g, b, alpha)


def _overlay(canvas: Image.Image) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A transparent layer to draw on, composited back at the end.

    Drawing translucent shapes straight onto the canvas smears them;
    drawing on an overlay and compositing once keeps the alpha honest.
    """
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    return layer, ImageDraw.Draw(layer)


def render_flow(canvas: Image.Image, palette: Palette, seed: int, rng: random.Random) -> None:
    """Thousands of thin lines drifting through a noise field.

    Each particle starts somewhere random, then walks step by step in the
    direction the noise field points, leaving a line behind it. Where the
    field curls, the lines curl with it — that's the whole effect.
    """
    width, height = canvas.size
    # Scale the field to the canvas: about four noise cells across the
    # short edge, whatever the size. An absolute scale would make small
    # renders look flat and huge ones look like static.
    field = NoiseField(seed, scale=4.0 / min(width, height))
    # One angle grid for the whole render — sampling it is far cheaper
    # than evaluating fbm() per particle step.
    cell = max(16, min(width, height) // 60)
    grid = field.angle_grid(width, height, cell)
    layer, draw = _overlay(canvas)

    count = min(MAX_FLOW_PARTICLES, max(500, (width * height) // 1200))
    step_len = max(5.0, min(width, height) / 160.0)
    for _ in range(count):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        color = rng.choice(palette.colors)
        alpha = rng.randint(30, 95)
        line_width = rng.choice((1, 1, 1, 2))
        for _ in range(FLOW_STEPS):
            angle = sample_angle(grid, cell, x, y)
            nx = x + math.cos(angle) * step_len
            ny = y + math.sin(angle) * step_len
            draw.line([(x, y), (nx, ny)], fill=hex_to_rgba(color, alpha), width=line_width)
            x, y = nx, ny
            if not (0 <= x < width and 0 <= y < height):
                break
    canvas.alpha_composite(layer)


def render_geo(canvas: Image.Image, palette: Palette, seed: int, rng: random.Random) -> None:
    """A Bauhaus-style grid: quarter-circles, half-discs and triangles.

    Every cell picks a shape and a colour at random; about one cell in
    five stays empty so the background breathes. The grid is the same
    count across sizes — only the cell size changes.
    """
    width, height = canvas.size
    layer, draw = _overlay(canvas)
    cell = max(48, min(width, height) // 10)
    cols = math.ceil(width / cell)
    rows = math.ceil(height / cell)

    for row in range(rows):
        for col in range(cols):
            if rng.random() < 0.18:
                continue  # leave the background showing
            x0 = col * cell
            y0 = row * cell
            x1 = min(x0 + cell, width)
            y1 = min(y0 + cell, height)
            # Edge cells get clipped by the canvas, so pads must come
            # from the cell's real size — a pad bigger than the cell
            # makes Pillow raise "y1 must be >= y0".
            cw = x1 - x0
            ch = y1 - y0
            color = rng.choice(palette.colors)
            shape = rng.choice(("quarter", "quarter", "half", "triangle", "diag", "dot", "ring"))
            if shape == "quarter":
                start = rng.choice((0, 90, 180, 270))
                draw.pieslice([x0, y0, x1, y1], start, start + 90, fill=hex_to_rgb(color))
            elif shape == "half":
                start = rng.choice((0, 90, 180, 270))
                draw.pieslice([x0, y0, x1, y1], start, start + 180, fill=hex_to_rgb(color))
            elif shape == "triangle":
                corner = rng.choice((0, 1, 2, 3))
                points = [
                    (x0, y0), (x1, y0), (x1, y1), (x0, y1),
                ]
                # Drop one corner; the triangle is the other three.
                del points[corner]
                draw.polygon(points, fill=hex_to_rgb(color))
            elif shape == "diag":
                if rng.random() < 0.5:
                    draw.polygon([(x0, y0), (x1, y0), (x0, y1)], fill=hex_to_rgb(color))
                else:
                    draw.polygon([(x1, y0), (x1, y1), (x0, y1)], fill=hex_to_rgb(color))
            elif shape == "dot":
                pad_x = min(cell // 4, cw // 4)
                pad_y = min(cell // 4, ch // 4)
                draw.ellipse([x0 + pad_x, y0 + pad_y, x1 - pad_x, y1 - pad_y], fill=hex_to_rgb(color))
            else:  # ring
                pad_x = min(cell // 6, cw // 4)
                pad_y = min(cell // 6, ch // 4)
                draw.ellipse(
                    [x0 + pad_x, y0 + pad_y, x1 - pad_x, y1 - pad_y],
                    outline=hex_to_rgb(color),
                    width=max(2, min(cw, ch) // 12),
                )
    canvas.alpha_composite(layer)


def render_waves(canvas: Image.Image, palette: Palette, seed: int, rng: random.Random) -> None:
    """Stacked sine-wave bands, like layered paper cutouts.

    Each band is a filled shape between two wavy lines. The waves are
    two sines added together so no two bands share the same curve, and
    a thin lighter line traces the top edge of each band.
    """
    width, height = canvas.size
    layer, draw = _overlay(canvas)
    bands = rng.randint(6, 9)
    band_h = height / bands
    # One frequency/phase pair per band edge, so bands don't line up.
    edges = []
    for _ in range(bands + 1):
        edges.append(
            (
                rng.uniform(0.6, 1.8),   # slow sine frequency
                rng.uniform(0.0, math.tau),  # slow sine phase
                rng.uniform(2.0, 4.5),   # fast sine frequency
                rng.uniform(0.0, math.tau),  # fast sine phase
                rng.uniform(0.10, 0.22),  # amplitude as a fraction of band height
            )
        )

    step = max(4, width // 240)
    for band in range(bands):
        color = palette.colors[band % len(palette.colors)]
        top = edges[band]
        bottom = edges[band + 1]
        y_base_top = band * band_h
        y_base_bottom = (band + 1) * band_h

        def edge_y(edge: tuple[float, float, float, float, float], base: float, x: int) -> float:
            f1, p1, f2, p2, amp = edge
            wave = math.sin(x / width * math.tau * f1 + p1) + 0.4 * math.sin(
                x / width * math.tau * f2 + p2
            )
            return base + wave * amp * band_h

        xs = list(range(0, width + step, step))
        top_points = [(x, edge_y(top, y_base_top, x)) for x in xs]
        bottom_points = [(x, edge_y(bottom, y_base_bottom, x)) for x in reversed(xs)]
        draw.polygon(top_points + bottom_points, fill=hex_to_rgba(color, 235))
        draw.line(top_points, fill=hex_to_rgba("#ffffff", 60), width=2)
    canvas.alpha_composite(layer)


def render_dots(canvas: Image.Image, palette: Palette, seed: int, rng: random.Random) -> None:
    """A halftone dot grid whose dot size follows the noise field.

    Big dots where the noise is high, small ones where it's low — from
    a distance it reads as a soft gradient, up close it's just dots.
    """
    width, height = canvas.size
    # Same relative-scale reasoning as the flow field: three noise cells
    # across the short edge, so small and large renders vary alike.
    field = NoiseField(seed, scale=3.0 / min(width, height), octaves=3)
    layer, draw = _overlay(canvas)
    spacing = max(18, min(width, height) // 36)
    for gy in range(0, height + spacing, spacing):
        for gx in range(0, width + spacing, spacing):
            jitter_x = rng.uniform(-spacing * 0.15, spacing * 0.15)
            jitter_y = rng.uniform(-spacing * 0.15, spacing * 0.15)
            cx = gx + jitter_x
            cy = gy + jitter_y
            n = field.at(cx, cy)
            radius = spacing * 0.55 * (0.2 + 0.8 * n)
            color = palette.colors[min(len(palette.colors) - 1, int(n * len(palette.colors)))]
            draw.ellipse(
                [cx - radius, cy - radius, cx + radius, cy + radius],
                fill=hex_to_rgba(color, 230),
            )
    canvas.alpha_composite(layer)


def render_rings(canvas: Image.Image, palette: Palette, seed: int, rng: random.Random) -> None:
    """Concentric arcs scattered around the canvas, like ripples.

    A handful of random centres, each with a few rings around it. Rings
    are usually broken arcs rather than full circles — full circles
    everywhere looks like a target, broken ones look like orbits.
    """
    width, height = canvas.size
    layer, draw = _overlay(canvas)
    centres = rng.randint(4, 7)
    for _ in range(centres):
        cx = rng.uniform(width * 0.1, width * 0.9)
        cy = rng.uniform(height * 0.1, height * 0.9)
        max_r = rng.uniform(min(width, height) * 0.12, min(width, height) * 0.45)
        rings = rng.randint(3, 7)
        for i in range(rings):
            radius = max_r * (i + 1) / rings
            color = palette.colors[(i + rng.randint(0, 1)) % len(palette.colors)]
            width_px = rng.choice((2, 3, 3, 5, 8))
            if rng.random() < 0.35:
                draw.ellipse(
                    [cx - radius, cy - radius, cx + radius, cy + radius],
                    outline=hex_to_rgb(color),
                    width=width_px,
                )
            else:
                start = rng.uniform(0, 360)
                span = rng.uniform(70, 310)
                draw.arc(
                    [cx - radius, cy - radius, cx + radius, cy + radius],
                    start,
                    start + span,
                    fill=hex_to_rgb(color),
                    width=width_px,
                )
    canvas.alpha_composite(layer)


STYLES: dict[str, Style] = {
    "flow": Style("flow", "Thin lines drifting through a noise field — the classic.", render_flow),
    "geo": Style("geo", "Bauhaus grid of quarter-circles, triangles and dots.", render_geo),
    "waves": Style("waves", "Stacked sine-wave bands, like layered paper.", render_waves),
    "dots": Style("dots", "Halftone dot grid sized by the noise field.", render_dots),
    "rings": Style("rings", "Scattered concentric arcs, like ripples.", render_rings),
}


def list_styles() -> list[Style]:
    """All styles, in a stable order."""
    return [STYLES[name] for name in sorted(STYLES)]


def get_style(name: str) -> Style:
    """Look a style up by name, or raise a helpful error."""
    key = name.strip().lower()
    if key in STYLES:
        return STYLES[key]
    raise UnknownStyleError(
        f"unknown style '{name}'. Run `huefield styles` to see them all."
    )
