import os
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from smart_organizer.mover import execute_move
from smart_organizer.organizer import UnsafeTargetError, check_target_is_safe, organize
from tests.helpers import TempDirTestCase, can_test_permissions, snapshot


class OrganizeBasicTests(TempDirTestCase):
    def test_dry_run_reports_but_changes_nothing(self):
        self.make("a.pdf")
        self.make("b.JPG")
        before = snapshot(self.root)
        result = organize(self.root, dry_run=True)
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(len(result.completed), 2)
        self.assertTrue(result.dry_run)
        self.assertTrue(result.success)

    def test_real_run_moves_files(self):
        self.make("a.pdf", "doc")
        result = organize(self.root)
        self.assertEqual((self.root / "Documents" / "a.pdf").read_text(), "doc")
        self.assertEqual([m.destination.name for m in result.completed], ["a.pdf"])
        self.assertEqual(result.failures, [])

    def test_exclude_leaves_listed_files_alone(self):
        keep = self.make("run.log")
        self.make("a.pdf")
        result = organize(self.root, exclude=[keep])
        self.assertTrue(keep.exists())
        self.assertEqual([m.source.name for m in result.planned], ["a.pdf"])

    def test_missing_directory_raises(self):
        with self.assertRaises(FileNotFoundError):
            organize(self.root / "nope")

    def test_unicode_and_spaces_in_names(self):
        self.make("my résumé final.pdf", "cv")
        self.make("写真 1.JPG", "photo")
        organize(self.root)
        self.assertEqual((self.root / "Documents" / "my résumé final.pdf").read_text(), "cv")
        self.assertEqual((self.root / "Images" / "写真 1.JPG").read_text(), "photo")

    def test_logging_records_start_moves_and_done(self):
        self.make("a.pdf")
        self.make("Documents/a.pdf", "existing")
        with self.assertLogs("smart_organizer", level="INFO") as captured:
            organize(self.root)
        text = "\n".join(captured.output)
        self.assertIn("START", text)
        self.assertIn("MOVED", text)
        self.assertIn("renamed to avoid overwriting", text)
        self.assertIn("DONE files=1 completed=1 failed=0", text)

    def test_dry_run_logging_uses_would_move(self):
        self.make("a.pdf")
        with self.assertLogs("smart_organizer", level="INFO") as captured:
            organize(self.root, dry_run=True)
        text = "\n".join(captured.output)
        self.assertIn("WOULD MOVE", text)
        self.assertNotIn("MOVED", text.replace("WOULD MOVE", ""))


class PerFileFailureTests(TempDirTestCase):
    def test_one_failure_does_not_stop_the_rest(self):
        self.make("a.pdf", "A")
        self.make("b.mp3", "B")
        self.make("c.png", "C")

        def flaky(move):
            if move.source.name == "b.mp3":
                raise PermissionError(13, "Permission denied")
            return execute_move(move)

        with mock.patch("smart_organizer.organizer.execute_move", side_effect=flaky):
            with self.assertLogs("smart_organizer", level="INFO") as captured:
                result = organize(self.root)

        self.assertEqual(sorted(m.source.name for m in result.completed), ["a.pdf", "c.png"])
        self.assertEqual([f.move.source.name for f in result.failures], ["b.mp3"])
        self.assertIsInstance(result.failures[0].error, PermissionError)
        self.assertFalse(result.success)
        self.assertEqual((self.root / "b.mp3").read_text(), "B")        # untouched
        self.assertTrue((self.root / "Documents" / "a.pdf").exists())  # others proceeded
        self.assertIn("ERROR:smart_organizer.organizer:FAILED", "\n".join(captured.output))

    def test_programming_bugs_are_not_swallowed(self):
        self.make("a.pdf")
        with mock.patch("smart_organizer.organizer.execute_move", side_effect=RuntimeError("bug")):
            with self.assertRaises(RuntimeError):
                organize(self.root)

    def test_file_named_others_cannot_move_into_itself_and_is_reported(self):
        # A file called 'Others' would need a folder called 'Others': impossible.
        self.make("Others", "stuck")
        result = organize(self.root)
        self.assertEqual(len(result.failures), 1)
        self.assertEqual((self.root / "Others").read_text(), "stuck")


@unittest.skipUnless(can_test_permissions(), "needs POSIX permissions and a non-root user")
class RealPermissionTests(TempDirTestCase):
    def test_read_only_directory_yields_failures_and_keeps_files(self):
        a = self.make("a.pdf", "A")
        b = self.make("b.mp3", "B")
        os.chmod(self.root, 0o555)
        self.addCleanup(os.chmod, self.root, 0o755)   # runs BEFORE the temp dir is deleted

        result = organize(self.root)

        self.assertEqual(len(result.failures), 2)
        self.assertEqual(result.completed, [])
        for failure in result.failures:
            self.assertIsInstance(failure.error, PermissionError)
        self.assertEqual(a.read_text(), "A")
        self.assertEqual(b.read_text(), "B")

    def test_unreadable_directory_raises_permission_error(self):
        self.make("a.pdf")
        os.chmod(self.root, 0o000)
        self.addCleanup(os.chmod, self.root, 0o755)
        with self.assertRaises(PermissionError):
            organize(self.root)


class SafetyGuardTests(TempDirTestCase):
    def test_filesystem_root_is_refused(self):
        with self.assertRaises(UnsafeTargetError):
            organize(Path(Path.cwd().anchor))

    def test_home_directory_is_refused(self):
        with mock.patch.object(Path, "home", return_value=self.root):
            with self.assertRaises(UnsafeTargetError):
                check_target_is_safe(self.root)

    def test_subfolder_of_home_is_allowed(self):
        sub = self.root / "Downloads"
        sub.mkdir()
        with mock.patch.object(Path, "home", return_value=self.root):
            check_target_is_safe(sub)  # no exception


class IntegrationNoDataLossTests(TempDirTestCase):
    EXTENSIONS = [".pdf", ".jpg", ".mp4", ".mp3", ".zip", ".py", ".xyz", ""]

    def _contents_everywhere(self) -> Counter:
        return Counter(p.read_text() for p in self.root.rglob("*") if p.is_file())

    def test_hundreds_of_files_nothing_lost_and_idempotent(self):
        for i in range(300):
            ext = self.EXTENSIONS[i % len(self.EXTENSIONS)]
            self.make(f"file_{i}{ext}", f"content-{i}")
        before = self._contents_everywhere()

        first = organize(self.root)
        self.assertEqual(len(first.completed), 300)
        self.assertEqual(first.failures, [])
        self.assertEqual(self._contents_everywhere(), before)            # nothing lost or altered
        self.assertEqual([p for p in self.root.iterdir() if p.is_file()], [])  # root is clean

        second = organize(self.root)                                      # idempotent
        self.assertEqual(second.planned, [])
        self.assertEqual(self._contents_everywhere(), before)

    def test_many_same_named_files_across_runs_all_survive(self):
        seen = set()
        for i in range(25):
            self.make("report.pdf", f"version-{i}")
            organize(self.root)
            seen.add(f"version-{i}")
        stored = {p.read_text() for p in (self.root / "Documents").iterdir()}
        self.assertEqual(stored, seen)
        self.assertEqual(len(list((self.root / "Documents").iterdir())), 25)


if __name__ == "__main__":
    unittest.main()
