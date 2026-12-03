"""Runs the real command in a separate process, exactly as a user would."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

from tests.helpers import TempDirTestCase, snapshot

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_tool(*args, **kwargs):
    return subprocess.run(
        [sys.executable, "-m", "smart_organizer", *args],
        cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=60, **kwargs,
    )


class EndToEndTests(TempDirTestCase):
    def test_dry_run_then_real_run(self):
        self.make("a.pdf", "doc")
        self.make("b.JPG", "img")
        before = snapshot(self.root)

        dry = run_tool(str(self.root), "--dry-run", "--no-log")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("DRY RUN", dry.stdout)
        self.assertEqual(snapshot(self.root), before)

        real = run_tool(str(self.root), "--no-log")
        self.assertEqual(real.returncode, 0, real.stderr)
        self.assertEqual((self.root / "Documents" / "a.pdf").read_text(), "doc")
        self.assertEqual((self.root / "Images" / "b.JPG").read_text(), "img")

    def test_missing_directory_exits_1_without_traceback(self):
        result = run_tool(str(self.root / "nope"), "--no-log")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_help_lists_options(self):
        result = run_tool("--help")
        self.assertEqual(result.returncode, 0)
        for option in ("--dry-run", "--log-file", "--no-log", "--version"):
            self.assertIn(option, result.stdout)

    def test_default_log_is_written_to_working_directory_not_target(self):
        self.make("a.pdf")
        cwd = self.root / "elsewhere"
        cwd.mkdir()
        target = self.root / "target"
        target.mkdir()
        (self.root / "a.pdf").rename(target / "a.pdf")
        env = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT)}
        result = subprocess.run(
            [sys.executable, "-m", "smart_organizer", str(target)],
            cwd=cwd, env=env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((cwd / "smart_organizer.log").exists())
        self.assertEqual([p.name for p in target.iterdir()], ["Documents"])  # no log inside target

    @unittest.skipUnless(os.name == "posix", "pipe behaviour differs on Windows")
    def test_closed_output_pipe_is_quiet(self):
        for i in range(3000):                          # enough output to exceed the pipe buffer
            self.make(f"file_{i:04d}.txt")
        proc = subprocess.Popen(
            [sys.executable, "-m", "smart_organizer", str(self.root), "--dry-run", "--no-log"],
            cwd=PROJECT_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        proc.stdout.readline()                         # like `| head -1`
        proc.stdout.close()
        stderr = proc.stderr.read()
        proc.stderr.close()
        proc.wait(timeout=60)
        self.assertNotIn("Traceback", stderr)
        self.assertNotIn("Broken pipe", stderr)


if __name__ == "__main__":
    unittest.main()
