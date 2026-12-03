"""Plans and performs file moves, without ever overwriting existing files.

Two-stage design:
  1. plan_moves()   decides what *would* happen. Reads the disk, changes nothing.
  2. execute_move() does one planned move for real.

Dry-run is simply "do stage 1, skip stage 2".
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .categorizer import categorize
from .config import CATEGORY_FOLDER_NAMES


@dataclass(frozen=True)
class PlannedMove:
    """One file's journey: where it is, where it will go, and why."""

    source: Path
    destination: Path
    category: str

    @property
    def renamed(self) -> bool:
        """True if the file gets a new name to avoid a collision."""
        return self.destination.name != self.source.name


def _is_taken(path: Path) -> bool:
    """True if anything (file, folder, or even a broken symlink) uses this path."""
    return path.exists() or path.is_symlink()


def unique_destination(destination: Path) -> Path:
    """Return `destination`, or the first free 'name (N).ext' variant.

    report.pdf -> report.pdf          (if free)
               -> report (1).pdf      (if report.pdf exists)
               -> report (2).pdf      (if (1) exists too)
    """
    if not _is_taken(destination):
        return destination

    counter = 1
    candidate = destination.with_name(f"{destination.stem} ({counter}){destination.suffix}")
    while _is_taken(candidate):
        counter += 1
        candidate = destination.with_name(f"{destination.stem} ({counter}){destination.suffix}")
    return candidate


def plan_moves(root: Path, files: list[Path]) -> list[PlannedMove]:
    """Decide the destination of every file. Does NOT modify the disk.

    Files whose names equal a category folder name (e.g. a plain file called
    'documents') are planned FIRST. They are filed under Others, which frees
    the name before we need to create the real folder. Python's sort is
    stable, so every other file keeps the scanner's order. (Decision D17.)
    """
    ordered = sorted(files, key=lambda f: f.name.casefold() not in CATEGORY_FOLDER_NAMES)
    plan = []
    for file in ordered:
        category = categorize(file)
        destination = unique_destination(root / category / file.name)
        plan.append(PlannedMove(file, destination, category))
    return plan


def execute_move(move: PlannedMove) -> PlannedMove:
    """Perform one planned move and return what actually happened.

    - Creates the category folder if needed.
    - Re-checks the destination right before moving, because the disk may have
      changed since the plan was made. If so, the final name can differ from
      the planned one, which is why the *actual* move is returned.
    - Errors (permissions, a file blocking the folder name, ...) propagate to
      the caller; nothing is swallowed here.
    """
    move.destination.parent.mkdir(parents=True, exist_ok=True)
    final_destination = unique_destination(move.destination)
    shutil.move(str(move.source), str(final_destination))
    return PlannedMove(move.source, final_destination, move.category)
