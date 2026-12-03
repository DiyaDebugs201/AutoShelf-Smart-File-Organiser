"""Finds the files that need organizing inside a directory."""

from __future__ import annotations

from pathlib import Path


def scan_directory(directory: Path) -> list[Path]:
    """Return a sorted list of the regular files directly inside `directory`.

    - Subfolders are skipped (this tool is non-recursive by design).
    - Symbolic links are skipped, so we never move something that merely
      points at a file elsewhere.
    - Raises FileNotFoundError if `directory` does not exist, and
      NotADirectoryError if it is a file. The caller decides how to
      report these; we never hide them.
    """
    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    files = [
        entry
        for entry in directory.iterdir()
        if entry.is_file() and not entry.is_symlink()
    ]
    return sorted(files)
