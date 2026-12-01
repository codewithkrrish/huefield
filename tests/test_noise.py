"""Noise tests: determinism is the whole contract here."""

import math

import pytest

from huefield.noise import NoiseField, fbm, sample_angle, value_noise


def test_value_noise_is_deterministic():
    assert value_noise(3.7, 9.2, 42) == value_noise(3.7, 9.2, 42)
    assert value_noise(3.7, 9.2, 42) != value_noise(3.7, 9.2, 43)


def test_value_noise_stays_in_range():
    for x in [0.0, 1.5, 123.456, -7.25]:
        for y in [0.0, 2.5, 99.1, -3.75]:
            assert 0.0 <= value_noise(x, y, 7) <= 1.0


def test_value_noise_is_smooth_not_random():
    # Neighbouring points should be close — that's what makes it noise,
    # not static. A jump bigger than 0.6 between adjacent samples means
    # the interpolation is broken.
    a = value_noise(10.0, 10.0, 5)
    b = value_noise(10.1, 10.0, 5)
    assert abs(a - b) < 0.6


def test_fbm_is_deterministic_and_in_range():
    assert fbm(1.2, 3.4, 99) == fbm(1.2, 3.4, 99)
    for seed in (0, 1, 12345):
        assert 0.0 <= fbm(5.5, 5.5, seed) <= 1.0


def test_noise_field_requires_int_seed():
    with pytest.raises(TypeError):
        NoiseField("42")  # type: ignore[arg-type]


def test_noise_field_angle_is_a_direction():
    field = NoiseField(42)
    angle = field.angle(100, 200)
    assert 0.0 <= angle <= math.tau * 2.0


def test_angle_grid_shape_and_sampling():
    field = NoiseField(11)
    grid = field.angle_grid(200, 100, 20)
    assert len(grid) == 100 // 20 + 2
    assert len(grid[0]) == 200 // 20 + 2
    # Sampling inside the grid never blows up, including at the edges.
    for x, y in [(0, 0), (199, 99), (100, 50), (199.9, 99.9)]:
        angle = sample_angle(grid, 20, x, y)
        assert 0.0 <= angle <= math.tau * 2.0


def test_angle_grid_is_deterministic():
    a = NoiseField(3).angle_grid(120, 80, 16)
    b = NoiseField(3).angle_grid(120, 80, 16)
    assert a == b
