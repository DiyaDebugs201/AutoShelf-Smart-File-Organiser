"""Command-line interface: parse arguments, run, print, return an exit code.

Exit codes:
  0  success
  1  fatal error (bad directory, unsafe target, ...); nothing was moved
  2  usage error (raised by argparse itself)
  3  finished, but at least one file could not be moved
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .logger import close_logging, setup_logging
from .organizer import RunResult, UnsafeTargetError, organize
from .mover import PlannedMove

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_PARTIAL = 3

DEFAULT_LOG_NAME = "smart_organizer.log"

logger = logging.getLogger(__name__)  # 'smart_organizer.cli'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="smart_organizer",
        description="Organize the files in a directory into category folders "
                    "(Documents, Images, Videos, Audio, Archives, Code, Others). "
                    "Files are never overwritten or deleted.",
    )
    parser.add_argument("directory", type=Path, help="Directory to organize")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show what would happen without changing any files",
    )
    log_group = parser.add_mutually_exclusive_group()
    log_group.add_argument(
        "--log-file", type=Path, metavar="PATH",
        help=f"Where to write the activity log (default: ./{DEFAULT_LOG_NAME})",
    )
    log_group.add_argument("--no-log", action="store_true", help="Do not write a log file")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _describe(move: PlannedMove, verb: str) -> str:
    note = "  (renamed: name already taken)" if move.renamed else ""
    return f"{verb}: {move.source.name} -> {move.category}/{move.destination.name}{note}"


def _print_result(result: RunResult, log_path: Path | None) -> None:
    verb = "would move" if result.dry_run else "moved"
    for move in result.completed:
        print(_describe(move, verb))
    for failure in result.failures:
        print(f"FAILED: {failure.move.source.name}: {failure.error}", file=sys.stderr)

    label = "Would move" if result.dry_run else "Moved"
    print(f"\nScanned {len(result.planned)} file(s). {label} {len(result.completed)}.")
    for category, count in sorted(Counter(m.category for m in result.completed).items()):
        print(f"  {category}: {count}")
    if result.failures:
        print(f"Failed: {len(result.failures)} file(s) were left where they were.", file=sys.stderr)
    if log_path is not None:
        print(f"Log: {log_path}")


def _run(args: argparse.Namespace, log_path: Path | None) -> int:
    # Never organize our own log file if it lives inside the target folder.
    exclude = [log_path] if log_path is not None else []
    try:
        result = organize(args.directory, dry_run=args.dry_run, exclude=exclude)
    except (OSError, UnsafeTargetError) as error:
        logger.error("ABORTED: %s", error)
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ERROR

    if args.dry_run:
        print("DRY RUN: no files will be changed.\n")
    _print_result(result, log_path)
    return EXIT_OK if result.success else EXIT_PARTIAL


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    args = build_parser().parse_args(argv)

    log_path: Path | None = None
    if not args.no_log:
        log_path = args.log_file or Path.cwd() / DEFAULT_LOG_NAME
    try:
        setup_logging(log_path)
    except OSError as error:
        print(f"Warning: cannot write log file {log_path} ({error}); "
              "continuing without a log.", file=sys.stderr)
        log_path = None
        setup_logging(None)

    try:
        return _run(args, log_path)
    finally:
        close_logging()
