"""Configuration: which file extensions belong to which category.

This is the ONLY place that knows about extensions. To support a new file
type, add its extension to the right set below; nothing else changes.
"""

from __future__ import annotations

DEFAULT_CATEGORY = "Others"

# Extensions are lowercase and include the leading dot, exactly as
# Path.suffix.lower() produces them.
CATEGORY_EXTENSIONS: dict[str, frozenset[str]] = {
    "Documents": frozenset({
        ".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt",
        ".xls", ".xlsx", ".csv", ".ppt", ".pptx",
    }),
    "Images": frozenset({
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tiff", ".heic",
    }),
    "Videos": frozenset({
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm",
    }),
    "Audio": frozenset({
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a",
    }),
    "Archives": frozenset({
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz",
    }),
    "Code": frozenset({
        ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".cs", ".go",
        ".rs", ".html", ".css", ".json", ".xml", ".sql", ".sh",
    }),
}


def build_extension_lookup(
    mapping: dict[str, frozenset[str]],
) -> dict[str, str]:
    """Invert {category: extensions} into {extension: category}.

    Raises ValueError if an extension is malformed or listed under two
    categories, so a typo in this file fails loudly instead of silently
    misfiling data.
    """
    lookup: dict[str, str] = {}
    for category, extensions in mapping.items():
        for ext in extensions:
            if not ext.startswith(".") or ext != ext.lower():
                raise ValueError(f"Malformed extension {ext!r} in {category!r}")
            if ext in lookup:
                raise ValueError(
                    f"Extension {ext!r} is in both {lookup[ext]!r} and {category!r}"
                )
            lookup[ext] = category
    return lookup


# Built once at import time; categorize() does a single O(1) lookup.
EXTENSION_TO_CATEGORY: dict[str, str] = build_extension_lookup(CATEGORY_EXTENSIONS)

# Names of the folders this tool creates, case-folded for comparison. Used to
# spot ordinary files whose names clash with a category folder (decision D17).
CATEGORY_FOLDER_NAMES: frozenset[str] = frozenset(
    name.casefold() for name in (*CATEGORY_EXTENSIONS, DEFAULT_CATEGORY)
)
