"""Seeded value noise — the deterministic randomness under every style.

The whole point of huefield is reproducibility: the same seed must draw
the same picture on any machine, in any process. So nothing here touches
``random.random()`` or the built-in ``hash()`` (both vary run to run);
everything derives from one integer hash of ``(x, y, seed)``.

This is value noise, not Perlin noise — a grid of hashed values, smoothly
interpolated. It's cheaper to compute and, for wallpaper art, looks just as
good. If you need true gradient noise, that's a different tool.
"""

from __future__ import annotations

import math

# How many octaves of noise get layered in fbm(). Four is the sweet spot
# I landed on: fewer looks blocky at wallpaper sizes, more costs time
# without visibly changing anything.
DEFAULT_OCTAVES = 4


def _hash2(ix: int, iy: int, seed: int) -> float:
    """Hash integer grid coords + seed to a float in [0, 1).

    Same inputs, same output, forever — no process randomness involved.
    """
    n = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = (((n >> 13) ^ n) * 1274126177) & 0xFFFFFFFF
    n = (n >> 16) ^ n
    return (n & 0xFFFFFFFF) / 4294967295.0


def _smooth(t: float) -> float:
    """Smoothstep: eases 0 -> 1 so neighbouring grid cells blend cleanly."""
    return t * t * (3.0 - 2.0 * t)


def value_noise(x: float, y: float, seed: int) -> float:
    """Single-octave value noise at continuous coords, in [0, 1]."""
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    u = _smooth(fx)
    v = _smooth(fy)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x: float, y: float, seed: int, octaves: int = DEFAULT_OCTAVES) -> float:
    """Fractal Brownian motion: layered value noise, normalised to [0, 1].

    Each octave doubles the frequency and halves the weight, which is what
    gives the noise its organic, cloudy feel instead of a flat grid.
    """
    total = 0.0
    amplitude = 0.5
    frequency = 1.0
    norm = 0.0
    for octave in range(octaves):
        total += amplitude * value_noise(x * frequency, y * frequency, seed + octave * 101)
        norm += amplitude
        amplitude *= 0.5
        frequency *= 2.0
    return total / norm if norm else 0.0


class NoiseField:
    """A seeded noise field over a canvas, with a fast angle grid.

    ``at()`` is fine for a few thousand samples. The flow style needs
    hundreds of thousands, so it precomputes :meth:`angle_grid` once and
    samples that instead — same numbers, a fraction of the time.
    """

    def __init__(self, seed: int, scale: float = 0.004, octaves: int = DEFAULT_OCTAVES) -> None:
        if not isinstance(seed, int):
            raise TypeError("seed must be an int")
        self.seed = seed
        self.scale = scale
        self.octaves = octaves

    def at(self, x: float, y: float) -> float:
        """Noise value in [0, 1] at canvas pixel (x, y)."""
        return fbm(x * self.scale, y * self.scale, self.seed, self.octaves)

    def angle(self, x: float, y: float) -> float:
        """A direction in radians, derived from the noise at (x, y).

        Multiplied by two full turns so the field curls instead of just
        drifting in one direction — that's what makes flow lines swirl.
        """
        return self.at(x, y) * math.tau * 2.0

    def angle_grid(self, width: int, height: int, cell: int) -> list[list[float]]:
        """Precompute angles on a coarse grid covering the canvas.

        Returns rows of angles with one extra row/column past each edge,
        so bilinear sampling never runs off the end.
        """
        cols = width // cell + 2
        rows = height // cell + 2
        return [
            [self.angle(cx * cell, cy * cell) for cx in range(cols)]
            for cy in range(rows)
        ]


def sample_angle(grid: list[list[float]], cell: int, x: float, y: float) -> float:
    """Bilinear-sample a precomputed angle grid at pixel (x, y)."""
    gx = x / cell
    gy = y / cell
    ix = int(gx)
    iy = int(gy)
    fx = gx - ix
    fy = gy - iy
    # Clamp to the grid so edge pixels don't index out of range.
    iy = min(iy, len(grid) - 2)
    ix = min(ix, len(grid[0]) - 2)
    top = grid[iy][ix] + (grid[iy][ix + 1] - grid[iy][ix]) * fx
    bottom = grid[iy + 1][ix] + (grid[iy + 1][ix + 1] - grid[iy + 1][ix]) * fx
    return top + (bottom - top) * fy
