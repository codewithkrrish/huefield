"""Command-line interface — a thin layer over the render pipeline.

All the real work lives in render.py, styles.py and palettes.py; this
file only parses arguments, turns them into calls, and turns failures
into one-line messages on stderr with the right exit code.

Exit codes: 0 success, 2 user error (bad flag, unknown name, existing
output), 1 anything unexpected.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from . import __version__
from .errors import HuefieldError
from .palettes import list_palettes
from .render import render_batch, render_one
from .styles import list_styles

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    """The full argument parser, kept in one place so tests can use it."""
    parser = argparse.ArgumentParser(
        prog="huefield",
        description="Wallpapers grown from a seed — generative art, reproducible by seed.",
    )
    parser.add_argument("--version", action="version", version=f"huefield {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="command")

    render_p = sub.add_parser("render", help="render one wallpaper")
    render_p.add_argument("--style", default="flow", help="art style (default: flow)")
    render_p.add_argument("--palette", default="sunset", help="colour palette (default: sunset)")
    render_p.add_argument("--seed", type=int, default=None, help="seed — same seed, same picture")
    render_p.add_argument("--size", default="phone", help="preset (phone, desktop, square, ...) or WxH")
    render_p.add_argument("-o", "--output", type=Path, default=None, help="output PNG path")
    render_p.add_argument("--force", action="store_true", help="overwrite the output file if it exists")
    render_p.add_argument("--dry-run", action="store_true", help="print what would be rendered, don't write it")

    batch_p = sub.add_parser("batch", help="render a set of wallpapers with consecutive seeds")
    batch_p.add_argument("--style", default="flow", help="art style (default: flow)")
    batch_p.add_argument("--palette", default="sunset", help="colour palette (default: sunset)")
    batch_p.add_argument("--seed", type=int, default=1, help="first seed of the batch (default: 1)")
    batch_p.add_argument("--count", type=int, default=5, help="how many to render (default: 5)")
    batch_p.add_argument("--size", default="phone", help="preset or WxH (default: phone)")
    batch_p.add_argument("-o", "--output", type=Path, default=Path("."), help="directory to write into (default: .)")
    batch_p.add_argument("--force", action="store_true", help="overwrite existing files")
    batch_p.add_argument("--dry-run", action="store_true", help="print the filenames, don't write them")

    random_p = sub.add_parser("random", help="one wallpaper, random style + palette + seed")
    random_p.add_argument("--size", default="phone", help="preset or WxH (default: phone)")
    random_p.add_argument("-o", "--output", type=Path, default=None, help="output PNG path")
    random_p.add_argument("--force", action="store_true", help="overwrite the output file if it exists")

    palettes_p = sub.add_parser("palettes", help="list the curated palettes")
    palettes_p.add_argument("--json", action="store_true", help="print as JSON instead of a table")

    sub.add_parser("styles", help="list the drawing styles")
    return parser


def _pick_seed(explicit: int | None) -> tuple[int, bool]:
    """Return (seed, was_random). A random seed is printed so it can be reused."""
    if explicit is not None:
        return explicit, False
    return random.randint(0, 999_999), True


def _cmd_render(args: argparse.Namespace) -> int:
    seed, was_random = _pick_seed(args.seed)
    if args.dry_run:
        print(f"would render: style={args.style} palette={args.palette} seed={seed} size={args.size}")
        if args.output:
            print(f"would write: {args.output}")
        return EXIT_OK
    path, width, height = render_one(
        args.style, args.palette, seed, args.size, args.output, force=args.force
    )
    note = f" (random seed — re-run with --seed {seed} to redraw it)" if was_random else ""
    print(f"wrote {path}  {width}x{height}  style={args.style} palette={args.palette} seed={seed}{note}")
    return EXIT_OK


def _cmd_batch(args: argparse.Namespace) -> int:
    paths = render_batch(
        args.style, args.palette, args.seed, args.count,
        args.size, args.output, force=args.force, dry_run=args.dry_run,
    )
    verb = "would write" if args.dry_run else "wrote"
    for path in paths:
        print(f"{verb} {path}")
    if not args.dry_run:
        print(f"{len(paths)} wallpapers, seeds {args.seed}-{args.seed + args.count - 1}")
    return EXIT_OK


def _cmd_random(args: argparse.Namespace) -> int:
    rng = random.Random()
    style = rng.choice(list_styles())
    palette = rng.choice(list_palettes())
    seed = rng.randint(0, 999_999)
    path, width, height = render_one(
        style.name, palette.name, seed, args.size, args.output, force=args.force
    )
    print(
        f"wrote {path}  {width}x{height}  "
        f"style={style.name} palette={palette.name} seed={seed}"
    )
    print(f"to redraw it: huefield render --style {style.name} --palette {palette.name} --seed {seed}")
    return EXIT_OK


def _cmd_palettes(args: argparse.Namespace) -> int:
    palettes = list_palettes()
    if args.json:
        print(json.dumps(
            [
                {"name": p.name, "background": p.background, "colors": list(p.colors), "blurb": p.blurb}
                for p in palettes
            ],
            indent=2,
        ))
        return EXIT_OK
    for palette in palettes:
        swatches = " ".join(palette.colors)
        print(f"{palette.name:<9} {palette.background}  {swatches}  — {palette.blurb}")
    return EXIT_OK


def _cmd_styles(args: argparse.Namespace) -> int:
    for style in list_styles():
        print(f"{style.name:<7} — {style.blurb}")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Entry point: parse args, run the subcommand, map errors to exit codes."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return EXIT_OK
    try:
        if args.command == "render":
            return _cmd_render(args)
        if args.command == "batch":
            return _cmd_batch(args)
        if args.command == "random":
            return _cmd_random(args)
        if args.command == "palettes":
            return _cmd_palettes(args)
        if args.command == "styles":
            return _cmd_styles(args)
        parser.error(f"unknown command '{args.command}'")
        return EXIT_USAGE
    except HuefieldError as exc:
        print(f"huefield: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except BrokenPipeError:
        return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
