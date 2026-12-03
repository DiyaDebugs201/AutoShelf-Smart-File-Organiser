"""The use case: organize one directory. Pure orchestration, no printing.

cli.py handles arguments, printing and exit codes. This module decides what
happens and returns a RunResult describing it, which keeps it easy to test.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .mover import PlannedMove, execute_move, plan_moves
from .scanner import scan_directory

logger = logging.getLogger(__name__)  # 'smart_organizer.organizer'


class UnsafeTargetError(ValueError):
    """Raised when the chosen directory is too dangerous to organize."""


@dataclass(frozen=True)
class Failure:
    """A move that could not be completed, and why. The source file is untouched."""

    move: PlannedMove
    error: OSError


@dataclass(frozen=True)
class RunResult:
    directory: Path
    dry_run: bool
    planned: list[PlannedMove]
    completed: list[PlannedMove]   # real moves done, or (dry-run) moves that WOULD happen
    failures: list[Failure]

    @property
    def success(self) -> bool:
        return not self.failures


def check_target_is_safe(directory: Path) -> None:
    """Refuse targets where organizing would be almost certainly a mistake."""
    resolved = directory.resolve()
    if resolved == Path(resolved.anchor):
        raise UnsafeTargetError(
            f"Refusing to organize a filesystem root ({resolved}). Choose a specific folder."
        )
    try:
        home = Path.home().resolve()
    except (RuntimeError, OSError):
        return
    if resolved == home:
        raise UnsafeTargetError(
            f"Refusing to organize your home directory ({resolved}). "
            "Choose a subfolder such as Downloads."
        )


def organize(
    directory: Path,
    dry_run: bool = False,
    exclude: Iterable[Path] = (),
) -> RunResult:
    """Scan, plan and (unless dry_run) move the files of `directory`.

    - Fatal problems (unsafe target, missing/unreadable directory) are raised.
    - Problems with an individual file are collected in RunResult.failures and
      the run continues with the next file (decision D16).
    - Bugs (non-OSError exceptions) are NOT caught; they surface loudly.
    - `exclude` lists files to leave alone (e.g. the active log file).
    """
    check_target_is_safe(directory)
    directory = directory.resolve()
    excluded = {Path(p).resolve() for p in exclude}

    logger.info("START directory=%s dry_run=%s", directory, dry_run)
    files = [f for f in scan_directory(directory) if f.resolve() not in excluded]
    plan = plan_moves(directory, files)

    completed: list[PlannedMove] = []
    failures: list[Failure] = []

    for move in plan:
        if dry_run:
            completed.append(move)
            logger.info("WOULD MOVE %s -> %s", move.source, move.destination)
            continue
        try:
            actual = execute_move(move)
        except OSError as error:
            failures.append(Failure(move, error))
            logger.error("FAILED %s: %s", move.source, error)
        else:
            completed.append(actual)
            note = " (renamed to avoid overwriting)" if actual.renamed else ""
            logger.info("MOVED %s -> %s%s", actual.source, actual.destination, note)

    logger.info(
        "DONE files=%d completed=%d failed=%d dry_run=%s",
        len(plan), len(completed), len(failures), dry_run,
    )
    return RunResult(directory, dry_run, plan, completed, failures)
