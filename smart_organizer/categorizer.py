"""Decides which category a single file belongs to."""

from __future__ import annotations

from pathlib import Path

from .config import DEFAULT_CATEGORY, EXTENSION_TO_CATEGORY


def categorize(path: Path) -> str:
    """Return the category name for `path`, based only on its extension.

    The comparison is case-insensitive, so 'PHOTO.JPG' is an image.
    Unknown or missing extensions return DEFAULT_CATEGORY ('Others').
    The file is never opened or touched; only its name is examined.
    """
    extension = path.suffix.lower()
    return EXTENSION_TO_CATEGORY.get(extension, DEFAULT_CATEGORY)
