import contextlib
import io
import logging
import unittest

from smart_organizer.logger import LOGGER_NAME, close_logging, setup_logging
from tests.helpers import TempDirTestCase


class LoggerTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.addCleanup(close_logging)   # always release file handles
        self.log_path = self.root / "logs" / "run.log"

    def test_creates_missing_parent_folder_and_writes_timestamped_lines(self):
        setup_logging(self.log_path)
        logging.getLogger(LOGGER_NAME + ".test").info("hello world")
        close_logging()
        text = self.log_path.read_text(encoding="utf-8")
        self.assertIn("INFO", text)
        self.assertIn("hello world", text)
        self.assertRegex(text, r"^\d{4}-\d{2}-\d{2} ")  # starts with a date

    def test_appends_across_runs(self):
        for message in ("first", "second"):
            setup_logging(self.log_path)
            logging.getLogger(LOGGER_NAME).info(message)
            close_logging()
        lines = self.log_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)

    def test_repeated_setup_does_not_duplicate_lines(self):
        setup_logging(self.log_path)
        setup_logging(self.log_path)
        logging.getLogger(LOGGER_NAME).info("once")
        close_logging()
        self.assertEqual(self.log_path.read_text(encoding="utf-8").count("once"), 1)

    def test_none_means_no_file_and_no_stderr_noise(self):
        setup_logging(None)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            logging.getLogger(LOGGER_NAME).error("should go nowhere")
        self.assertEqual(err.getvalue(), "")
        self.assertFalse(self.log_path.exists())

    def test_unwritable_location_raises_oserror(self):
        blocker = self.make("blocker")                  # a FILE, so it can't be a parent folder
        with self.assertRaises(OSError):
            setup_logging(blocker / "x.log")

    def test_unicode_is_written_correctly(self):
        setup_logging(self.log_path)
        logging.getLogger(LOGGER_NAME).info("résumé 日本語")
        close_logging()
        self.assertIn("résumé 日本語", self.log_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
