"""Logging setup: an audit trail written to a file.

Design (see decision D15):
- All modules log through child loggers of 'smart_organizer'
  (e.g. 'smart_organizer.organizer'); only THIS module attaches handlers.
- The file gets timestamps and levels. User-facing messages are printed by
  the CLI itself, so the log is a separate, permanent record.
"""

from __future__ import annotations

import logging
from pathlib import Path

LOGGER_NAME = "smart_organizer"
LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(message)s"


def close_logging() -> None:
    """Close and detach every handler so file handles are released.

    A NullHandler is put back afterwards so the logger is never handler-less
    (with zero handlers Python would print WARNING/ERROR lines to stderr).
    """
    logger = logging.getLogger(LOGGER_NAME)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    logger.addHandler(logging.NullHandler())


def setup_logging(log_file: Path | None) -> None:
    """Configure logging to append to `log_file` (UTF-8), or to nowhere if None.

    Raises OSError if the file cannot be opened; the caller decides what to do.
    Safe to call repeatedly: old handlers are removed first, so lines are
    never written twice.
    """
    close_logging()
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False  # do not leak into the root logger / other libraries

    if log_file is None:
        return  # close_logging() already left a NullHandler: "no logging wanted"

    log_file.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(handler)
