import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from smart_organizer import __version__
from smart_organizer.cli import main
from smart_organizer.mover import execute_move
from tests.helpers import TempDirTestCase, snapshot


def run_cli(*args):
    """Run main() capturing output. Adds --no-log unless a log option is given,
    so tests never write smart_organizer.log into the working directory."""
    args = list(args)
    if "--log-file" not in args and "--no-log" not in args:
        args.append("--no-log")
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CliTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self._logdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._logdir.cleanup)
        self.logdir = Path(self._logdir.name)

    # --- dry run ---------------------------------------------------------
    def test_dry_run_changes_nothing(self):
        self.make("a.pdf")
        self.make("b.JPG")
        self.make("README")
        self.make("Documents/a.pdf", "existing")
        before = snapshot(self.root)

        code, out, err = run_cli(str(self.root), "--dry-run")

        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.root), before)
        self.assertIn("DRY RUN", out)
        self.assertIn("would move: a.pdf -> Documents/a (1).pdf", out)
        self.assertIn("would move: b.JPG -> Images/b.JPG", out)
        self.assertIn("Would move 3.", out)
        self.assertEqual(err, "")

    # --- real run --------------------------------------------------------
    def test_real_run_organizes_files(self):
        self.make("a.pdf", "doc")
        self.make("b.JPG", "img")
        self.make("README", "other")
        code, out, _ = run_cli(str(self.root))

        self.assertEqual(code, 0)
        self.assertEqual((self.root / "Documents" / "a.pdf").read_text(), "doc")
        self.assertEqual((self.root / "Images" / "b.JPG").read_text(), "img")
        self.assertEqual((self.root / "Others" / "README").read_text(), "other")
        self.assertIn("moved: a.pdf -> Documents/a.pdf", out)
        self.assertIn("Scanned 3 file(s). Moved 3.", out)
        self.assertIn("Documents: 1", out)

    def test_second_run_is_a_no_op(self):
        self.make("a.pdf")
        run_cli(str(self.root))
        after_first = snapshot(self.root)
        code, out, _ = run_cli(str(self.root))
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.root), after_first)
        self.assertIn("Scanned 0 file(s).", out)

    def test_new_duplicate_after_first_run_is_kept_separately(self):
        self.make("report.pdf", "first")
        run_cli(str(self.root))
        self.make("report.pdf", "second")
        run_cli(str(self.root))
        self.assertEqual((self.root / "Documents" / "report.pdf").read_text(), "first")
        self.assertEqual((self.root / "Documents" / "report (1).pdf").read_text(), "second")

    def test_subfolders_are_left_alone(self):
        self.make("keep/nested.pdf", "nested")
        run_cli(str(self.root))
        self.assertEqual((self.root / "keep" / "nested.pdf").read_text(), "nested")

    def test_empty_directory(self):
        code, out, _ = run_cli(str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("Scanned 0 file(s).", out)
        self.assertEqual(snapshot(self.root), {})

    def test_plain_file_named_like_a_category_is_moved_aside_first(self):
        self.make("Documents", "blocker")
        self.make("a.pdf", "precious")
        code, _, err = run_cli(str(self.root))
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual((self.root / "Others" / "Documents").read_text(), "blocker")
        self.assertEqual((self.root / "Documents" / "a.pdf").read_text(), "precious")

    # --- errors and exit codes ------------------------------------------
    def test_missing_directory_returns_exit_1(self):
        code, out, err = run_cli("/definitely/not/a/real/dir")
        self.assertEqual(code, 1)
        self.assertIn("Error:", err)
        self.assertEqual(out, "")

    def test_filesystem_root_is_refused_with_exit_1(self):
        code, _, err = run_cli(Path.cwd().anchor)
        self.assertEqual(code, 1)
        self.assertIn("Refusing", err)

    def test_partial_failure_returns_exit_3_and_reports_each_failure(self):
        self.make("a.pdf", "A")
        self.make("b.mp3", "B")

        def flaky(move):
            if move.source.name == "b.mp3":
                raise PermissionError(13, "Permission denied")
            return execute_move(move)

        with mock.patch("smart_organizer.organizer.execute_move", side_effect=flaky):
            code, out, err = run_cli(str(self.root))

        self.assertEqual(code, 3)
        self.assertIn("Moved 1.", out)
        self.assertIn("FAILED: b.mp3", err)
        self.assertIn("Failed: 1 file(s)", err)
        self.assertEqual((self.root / "b.mp3").read_text(), "B")

    def test_symlink_blocking_folder_name_is_a_reported_failure(self):
        target = self.make("elsewhere.dat", "target")
        try:
            (self.root / "Documents").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not supported here")
        self.make("a.pdf", "precious")
        code, _, err = run_cli(str(self.root))
        self.assertEqual(code, 3)
        self.assertIn("FAILED: a.pdf", err)
        self.assertEqual((self.root / "a.pdf").read_text(), "precious")

    def test_no_arguments_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main([])
        self.assertEqual(caught.exception.code, 2)

    def test_version_flag(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as caught:
                main(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn(__version__, out.getvalue())

    # --- logging ---------------------------------------------------------
    def test_log_file_records_the_run(self):
        self.make("a.pdf")
        log = self.logdir / "run.log"
        code, out, _ = run_cli(str(self.root), "--log-file", str(log))
        self.assertEqual(code, 0)
        text = log.read_text(encoding="utf-8")
        self.assertIn("START", text)
        self.assertIn("MOVED", text)
        self.assertIn("DONE files=1 completed=1 failed=0", text)
        self.assertIn(f"Log: {log}", out)

    def test_fatal_error_is_logged(self):
        log = self.logdir / "run.log"
        code, _, _ = run_cli(str(self.root / "missing"), "--log-file", str(log))
        self.assertEqual(code, 1)
        self.assertIn("ABORTED", log.read_text(encoding="utf-8"))

    def test_log_file_inside_target_is_never_organized(self):
        self.make("a.pdf")
        log = self.root / "run.log"
        for _ in range(2):                                   # run twice on purpose
            code, _, _ = run_cli(str(self.root), "--log-file", str(log))
            self.assertEqual(code, 0)
        self.assertTrue(log.exists())
        self.assertFalse((self.root / "Others" / "run.log").exists())

    def test_log_file_inside_target_is_ignored_in_dry_run_too(self):
        log = self.root / "run.log"
        code, out, _ = run_cli(str(self.root), "--dry-run", "--log-file", str(log))
        self.assertEqual(code, 0)
        self.assertNotIn("run.log ->", out)

    def test_unwritable_log_warns_but_still_organizes(self):
        blocker = self.logdir / "blocker"
        blocker.write_text("i am a file")
        self.make("a.pdf", "doc")
        code, out, err = run_cli(str(self.root), "--log-file", str(blocker / "x.log"))
        self.assertEqual(code, 0)
        self.assertIn("Warning: cannot write log file", err)
        self.assertNotIn("Log:", out)
        self.assertTrue((self.root / "Documents" / "a.pdf").exists())

    def test_no_log_flag_creates_no_log(self):
        self.make("a.pdf")
        run_cli(str(self.root), "--no-log")
        self.assertEqual([p.name for p in self.root.iterdir()], ["Documents"])


if __name__ == "__main__":
    unittest.main()
