# huefield

Wallpapers grown from a seed. Pick a style, pick a palette, pick a seed — huefield draws you a phone or desktop background. Same seed, same picture, every time, on any machine.

I kept re-downloading the same handful of wallpapers from the same handful of sites, and every "wallpaper generator" I found either wanted an account or spat out the same gradient with a different hue slider. I wanted something I could run from a terminal, get a fresh background in a second, and re-draw the exact same one later if I liked it. So I built this.

No account. No network calls. One dependency (Pillow), and everything runs on your machine.

## What it looks like

These are real outputs, straight from the commands under each one:

| flow · sunset · seed 7 | geo · forest · seed 42 |
|---|---|
| ![flow style, sunset palette](examples/flow-sunset.png) | ![geo style, forest palette](examples/geo-forest.png) |

| waves · ocean · seed 3 | dots · candy · seed 12 | rings · neon · seed 11 |
|---|---|---|
| ![waves style, ocean palette](examples/waves-ocean.png) | ![dots style, candy palette](examples/dots-candy.png) | ![rings style, neon palette](examples/rings-neon.png) |

## Install

```bash
pip install git+https://github.com/codewithkrrish/huefield.git
```

Requires Python 3.9+ and Pillow (installed automatically).

Or clone it and run it without installing:

```bash
git clone https://github.com/codewithkrrish/huefield.git
cd huefield
pip install Pillow
python -m huefield render --style flow --palette sunset --seed 7
```

## Usage

```bash
huefield render --style flow --palette sunset --seed 7
# wrote huefield-flow-sunset-7-1080x1920.png  1080x1920  style=flow palette=sunset seed=7

huefield render --style geo --palette forest --seed 42 --size desktop -o ~/Pictures/wall.png
huefield render --style waves --palette ocean --size 2560x1440
huefield random --size square        # surprise me, then tell me the seed so I can redraw it
huefield batch --style rings --palette neon --seed 100 --count 5 --size phone -o ~/Pictures/
huefield palettes                    # list all 10 palettes
huefield palettes --json             # same list, as JSON, for scripts
huefield styles                      # list all 5 styles
```

Leave `--seed` off and huefield picks one at random — then prints it, so you can re-run with that exact seed and get the exact same picture back. That's the whole trick: a wallpaper you like is just a number you can keep.

### Sizes

Presets: `phone` (1080×1920), `desktop` (1920×1080), `square` (1080×1080), `story` (1080×1920), `ultrawide` (2560×1080), `banner` (1500×500), `poster` (1080×1350). Or pass any size directly: `--size 1440x2560`. Edges are capped at 100–8000px — past that, Pillow starts eating real memory and the render stops being instant.

### Styles

| Style | What it does |
|---|---|
| `flow` | Thousands of thin lines drifting through a seeded noise field. The classic. |
| `geo` | Bauhaus grid — quarter-circles, half-discs, triangles and dots. |
| `waves` | Stacked sine-wave bands, like layered paper cutouts. |
| `dots` | Halftone dot grid, dot size following the noise field. |
| `rings` | Scattered concentric arcs, like ripples. |

### Palettes

Ten, picked by hand: `sunset`, `forest`, `ocean`, `ember`, `arctic`, `candy`, `mono`, `neon`, `sand`, `ink`. Three of them (`arctic`, `candy`, `sand`) are light backgrounds, for when a dark wallpaper doesn't fit. Run `huefield palettes` to see them all with their colours.

### Safety notes

- huefield never overwrites a file unless you pass `--force`. Run it twice with the same seed and the second run will stop and tell you the file exists.
- Writes are atomic (temp file + rename), so a crash mid-render can't leave you a half-written PNG.
- `batch --dry-run` and `render --dry-run` print what would happen without writing anything.
- Errors go to stderr in plain language with exit code 2 — no tracebacks.

## Project structure

```
huefield/
├── src/huefield/
│   ├── cli.py       # argument parsing + exit codes, nothing else
│   ├── render.py    # sizes, filenames, atomic saves, batch runs
│   ├── styles.py    # the five drawing styles
│   ├── palettes.py  # the ten curated palettes
│   ├── noise.py     # seeded value noise (the deterministic part)
│   └── errors.py    # user-facing error types
├── tests/           # pytest — determinism, sizes, CLI exit codes
└── examples/        # wallpapers rendered by the commands in this README
```

## Limitations

Honest ones, since they matter if you use this a lot:

- The noise is value noise, not Perlin noise. It looks the same at wallpaper scale and it's faster to compute, but if you zoom right in you'll see the grid it comes from.
- Flow-field renders at 4K-ish sizes take a few seconds — the particle count scales with canvas area, and Pillow draws lines one at a time.
- No SVG export. These are raster PNGs; the art is made of pixels, not paths.
- Colours are fixed palettes, not a full colour picker. If you want your own palette, that's the first thing I'd add — the code is set up for it (`palettes.py` is one dict).

## License

MIT — see [LICENSE](LICENSE).

Made by [Krrish](https://github.com/codewithkrrish).
