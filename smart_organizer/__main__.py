"""Allows running the tool with:  python -m smart_organizer <directory>"""

import os
import sys

from .cli import main


def run() -> int:
    """Run the CLI, handling a closed output pipe quietly (decision D18).

    Example: `python -m smart_organizer big_folder --dry-run | head -3`
    `head` exits early; further writes raise BrokenPipeError. That is not an
    error in our program, so we exit without a traceback.
    """
    try:
        return main()
    except BrokenPipeError:
        # Python would raise again while flushing at exit; point stdout at
        # /dev/null so shutdown is quiet (recipe from the Python docs).
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


if __name__ == "__main__":
    raise SystemExit(run())
