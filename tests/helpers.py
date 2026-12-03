"""Shared test helpers."""

import os
import tempfile
import unittest
from pathlib import Path


def snapshot(root: Path) -> dict:
    """Capture every path under root (and file contents) to compare before/after."""
    result = {}
    for path in sorted(root.rglob("*")):
        key = path.relative_to(root).as_posix()
        result[key] = path.read_text() if path.is_file() else "<dir>"
    return result


def can_test_permissions() -> bool:
    """chmod-based tests only make sense on POSIX and when not running as root."""
    return os.name == "posix" and os.geteuid() != 0


class TempDirTestCase(unittest.TestCase):
    """Gives every test a private, auto-deleted temporary directory: self.root."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def make(self, relative: str, content: str = "x") -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path
