"""The render pipeline: sizes, filenames, atomic saves, batch runs.

This is the boring-but-important layer — it turns a (style, palette,
seed, size) into a PNG file on disk without ever clobbering something
the user didn't ask it to clobber.
"""

from __future__ import annotations

import os
import random
import re
from pathlib import Path

from PIL import Image

from .errors import BadSizeError, HuefieldError, OutputExistsError
from .palettes import Palette, get_palette
from .styles import Style, get_style

# Preset canvas sizes. Phone and story share dimensions on purpose —
# a story background IS a phone wallpaper with different content on top.
SIZES: dict[str, tuple[int, int]] = {
    "phone": (1080, 1920),
    "desktop": (1920, 1080),
    "square": (1080, 1080),
    "story": (1080, 1920),
    "ultrawide": (2560, 1080),
    "banner": (1500, 500),
    "poster": (1080, 1350),
}

# Smallest and largest canvas edge I'll accept for a custom size.
# Below 100px nothing is visible; above 8000px Pillow starts eating
# real memory and the render takes minutes, not seconds.
MIN_EDGE = 100
MAX_EDGE = 8000

_SIZE_RE = re.compile(r"^(\d+)\s*[xX]\s*(\d+)$")


def parse_size(spec: str) -> tuple[int, int]:
    """Turn a --size value into (width, height).

    Accepts a preset name (``phone``) or an explicit size (``1080x1920``).
    Anything else raises BadSizeError with the list of presets.
    """
    key = spec.strip().lower()
    if key in SIZES:
        return SIZES[key]
    match = _SIZE_RE.match(key)
    if match:
        width, height = int(match.group(1)), int(match.group(2))
        if MIN_EDGE <= width <= MAX_EDGE and MIN_EDGE <= height <= MAX_EDGE:
            return width, height
        raise BadSizeError(
            f"size {width}x{height} is outside the allowed range "
            f"{MIN_EDGE}-{MAX_EDGE}px per edge."
        )
    presets = ", ".join(sorted(SIZES))
    raise BadSizeError(
        f"unknown size '{spec}'. Use a preset ({presets}) or WxH like 1080x1920."
    )


def render_wallpaper(style: Style, palette: Palette, seed: int, width: int, height: int) -> Image.Image:
    """Draw one wallpaper and return it as an RGBA image."""
    canvas = Image.new("RGBA", (width, height), palette.background)
    rng = random.Random(seed)
    style.render(canvas, palette, seed, rng)
    return canvas


def default_filename(style: Style, palette: Palette, seed: int, width: int, height: int) -> str:
    """A filename that says what the picture is, so a folder of them stays readable."""
    return f"huefield-{style.name}-{palette.name}-{seed}-{width}x{height}.png"


def save_png(image: Image.Image, path: Path, force: bool = False) -> Path:
    """Save a PNG atomically: write to a temp file, then rename over.

    A crash mid-write leaves the old file (or nothing), never a half
    PNG. Refuses to overwrite an existing file unless ``force`` is set.
    """
    if path.exists() and not force:
        raise OutputExistsError(
            f"{path} already exists — pass --force to overwrite it, "
            "or pick a different output name."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        image.convert("RGB").save(tmp_path, format="PNG")
        os.replace(tmp_path, path)
    except BaseException:
        # Never leave a stray .tmp behind for the user to wonder about.
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    return path


def render_one(
    style_name: str,
    palette_name: str,
    seed: int,
    size_spec: str,
    output: Path | None,
    force: bool = False,
) -> tuple[Path, int, int]:
    """Render one wallpaper and save it. Returns (path, width, height)."""
    style = get_style(style_name)
    palette = get_palette(palette_name)
    width, height = parse_size(size_spec)
    image = render_wallpaper(style, palette, seed, width, height)
    if output is None:
        output = Path.cwd() / default_filename(style, palette, seed, width, height)
    saved = save_png(image, output, force=force)
    return saved, width, height


def render_batch(
    style_name: str,
    palette_name: str,
    base_seed: int,
    count: int,
    size_spec: str,
    out_dir: Path,
    force: bool = False,
    dry_run: bool = False,
) -> list[Path]:
    """Render ``count`` wallpapers with consecutive seeds into ``out_dir``.

    Seeds run base_seed, base_seed+1, ... so a batch is reproducible too:
    re-running the same batch command redraws the same set. With
    ``dry_run``, just return the paths that would be written.
    """
    if count < 1:
        raise HuefieldError("batch --count has to be at least 1.")
    if count > 50:
        raise HuefieldError("batch --count is capped at 50 — that's already a lot of wallpapers.")
    style = get_style(style_name)
    palette = get_palette(palette_name)
    width, height = parse_size(size_spec)

    paths: list[Path] = []
    for i in range(count):
        seed = base_seed + i
        path = out_dir / default_filename(style, palette, seed, width, height)
        paths.append(path)
        if dry_run:
            continue
        image = render_wallpaper(style, palette, seed, width, height)
        save_png(image, path, force=force)
    return paths
