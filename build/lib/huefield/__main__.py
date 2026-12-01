"""Allow `python -m huefield ...` to work."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
