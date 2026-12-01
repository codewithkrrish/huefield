"""Errors that huefield can explain in plain language.

Every user-facing failure in the CLI goes through one of these, so the
person running it gets a sentence they can act on instead of a traceback.
"""

from __future__ import annotations


class HuefieldError(Exception):
    """Base class for errors the user can fix themselves."""


class UnknownStyleError(HuefieldError):
    """Raised when --style names something that isn't a style."""


class UnknownPaletteError(HuefieldError):
    """Raised when --palette names something that isn't a palette."""


class BadSizeError(HuefieldError):
    """Raised when --size is neither a preset nor WxH."""


class OutputExistsError(HuefieldError):
    """Raised when the output file exists and --force wasn't given."""


class BadSeedError(HuefieldError):
    """Raised when --seed isn't a usable integer."""
