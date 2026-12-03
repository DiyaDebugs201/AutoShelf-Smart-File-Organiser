import tempfile
import unittest
from pathlib import Path

from smart_organizer.scanner import scan_directory


class ScanDirectoryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_empty_directory_returns_empty_list(self):
        self.assertEqual(scan_directory(self.root), [])

    def test_returns_files_sorted(self):
        for name in ("b.txt", "a.txt", "c.txt"):
            (self.root / name).write_text("x")
        names = [p.name for p in scan_directory(self.root)]
        self.assertEqual(names, ["a.txt", "b.txt", "c.txt"])

    def test_skips_subdirectories_and_their_contents(self):
        (self.root / "top.txt").write_text("x")
        sub = self.root / "sub"
        sub.mkdir()
        (sub / "nested.txt").write_text("x")
        names = [p.name for p in scan_directory(self.root)]
        self.assertEqual(names, ["top.txt"])

    def test_includes_hidden_and_extensionless_files(self):
        (self.root / ".hidden").write_text("x")
        (self.root / "README").write_text("x")
        names = [p.name for p in scan_directory(self.root)]
        self.assertEqual(names, [".hidden", "README"])

    def test_missing_directory_raises(self):
        with self.assertRaises(FileNotFoundError):
            scan_directory(self.root / "does_not_exist")

    def test_file_instead_of_directory_raises(self):
        file = self.root / "file.txt"
        file.write_text("x")
        with self.assertRaises(NotADirectoryError):
            scan_directory(file)

    def test_symlinks_are_skipped(self):
        target = self.root / "real.txt"
        target.write_text("x")
        link = self.root / "link.txt"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not supported here")
        names = [p.name for p in scan_directory(self.root)]
        self.assertEqual(names, ["real.txt"])


if __name__ == "__main__":
    unittest.main()
