"""Render pipeline tests: sizes, filenames, atomic saves, batches."""

from pathlib import Path

import pytest
from PIL import Image

from huefield.errors import BadSizeError, HuefieldError, OutputExistsError
from huefield.palettes import get_palette
from huefield.render import (
    SIZES,
    default_filename,
    parse_size,
    render_batch,
    render_one,
    save_png,
)
from huefield.styles import get_style


def test_size_presets_are_sane():
    assert SIZES["phone"] == (1080, 1920)
    assert SIZES["desktop"] == (1920, 1080)
    assert SIZES["square"] == (1080, 1080)
    assert SIZES["banner"] == (1500, 500)
    for width, height in SIZES.values():
        assert width >= 100 and height >= 100


def test_parse_size_accepts_presets_and_w_x_h():
    assert parse_size("phone") == (1080, 1920)
    assert parse_size("Desktop") == (1920, 1080)
    assert parse_size("1080x1920") == (1080, 1920)
    assert parse_size("800X600") == (800, 600)
    assert parse_size("  square  ") == (1080, 1080)


def test_parse_size_rejects_garbage():
    with pytest.raises(BadSizeError, match="unknown size"):
        parse_size("huge")
    with pytest.raises(BadSizeError, match="unknown size"):
        parse_size("1080")
    with pytest.raises(BadSizeError, match="outside the allowed range"):
        parse_size("50x50")
    with pytest.raises(BadSizeError, match="outside the allowed range"):
        parse_size("9000x9000")


def test_default_filename_says_what_it_is():
    name = default_filename(get_style("flow"), get_palette("sunset"), 42, 1080, 1920)
    assert name == "huefield-flow-sunset-42-1080x1920.png"


def test_save_png_writes_a_real_png(tmp_path):
    image = Image.new("RGBA", (40, 30), (10, 20, 30, 255))
    path = tmp_path / "out.png"
    saved = save_png(image, path)
    assert saved == path
    assert Image.open(path).size == (40, 30)
    assert path.suffix == ".png"


def test_save_png_refuses_overwrite_without_force(tmp_path):
    image = Image.new("RGBA", (10, 10), (0, 0, 0, 255))
    path = tmp_path / "out.png"
    save_png(image, path)
    with pytest.raises(OutputExistsError, match="--force"):
        save_png(image, path)
    # ...but --force works, and the file is still a valid PNG afterwards.
    save_png(image, path, force=True)
    assert Image.open(path).size == (10, 10)


def test_save_png_never_leaves_a_tmp_file(tmp_path):
    image = Image.new("RGBA", (10, 10), (0, 0, 0, 255))
    save_png(image, tmp_path / "out.png")
    assert list(tmp_path.glob("*.tmp")) == []


def test_render_one_writes_to_given_path(tmp_path):
    path, width, height = render_one(
        "dots", "ocean", 5, "200x300", tmp_path / "wall.png"
    )
    assert path == tmp_path / "wall.png"
    assert (width, height) == (200, 300)
    assert Image.open(path).size == (200, 300)


def test_render_one_default_name_lands_in_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path, _, _ = render_one("rings", "neon", 9, "200x200", None)
    assert path == tmp_path / "huefield-rings-neon-9-200x200.png"
    assert path.exists()


def test_render_batch_creates_consecutive_seeds(tmp_path):
    paths = render_batch("geo", "forest", 10, 3, "200x200", tmp_path)
    assert len(paths) == 3
    assert [p.name for p in paths] == [
        "huefield-geo-forest-10-200x200.png",
        "huefield-geo-forest-11-200x200.png",
        "huefield-geo-forest-12-200x200.png",
    ]
    assert all(p.exists() for p in paths)


def test_render_batch_dry_run_writes_nothing(tmp_path):
    paths = render_batch("geo", "forest", 10, 3, "200x200", tmp_path, dry_run=True)
    assert len(paths) == 3
    assert list(tmp_path.iterdir()) == []


def test_render_batch_rejects_silly_counts(tmp_path):
    with pytest.raises(HuefieldError, match="at least 1"):
        render_batch("geo", "forest", 1, 0, "200x200", tmp_path)
    with pytest.raises(HuefieldError, match="capped at 50"):
        render_batch("geo", "forest", 1, 51, "200x200", tmp_path)
