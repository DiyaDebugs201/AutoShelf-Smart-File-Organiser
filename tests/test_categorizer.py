import unittest
from pathlib import Path

from smart_organizer.categorizer import categorize
from smart_organizer.config import (
    CATEGORY_EXTENSIONS, CATEGORY_FOLDER_NAMES, build_extension_lookup,
)


class CategorizeTests(unittest.TestCase):
    def test_known_extensions(self):
        cases = {
            "report.pdf": "Documents", "pic.png": "Images", "clip.mp4": "Videos",
            "song.mp3": "Audio", "bundle.zip": "Archives", "main.py": "Code",
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(categorize(Path(name)), expected)

    def test_case_insensitive(self):
        self.assertEqual(categorize(Path("PHOTO.JPG")), "Images")
        self.assertEqual(categorize(Path("Notes.TxT")), "Documents")

    def test_unknown_extension_is_others(self):
        self.assertEqual(categorize(Path("mystery.xyz")), "Others")

    def test_no_extension_is_others(self):
        self.assertEqual(categorize(Path("README")), "Others")

    def test_hidden_file_has_no_extension(self):
        # Path('.gitignore').suffix is '' because the dot is part of the name.
        self.assertEqual(categorize(Path(".gitignore")), "Others")

    def test_double_extension_uses_last_suffix(self):
        self.assertEqual(Path("backup.tar.gz").suffix, ".gz")
        self.assertEqual(categorize(Path("backup.tar.gz")), "Archives")

    def test_directory_part_of_path_is_ignored(self):
        self.assertEqual(categorize(Path("/some/dir.pdf/file.mp3")), "Audio")


class ConfigTests(unittest.TestCase):
    def test_every_category_has_extensions(self):
        for category, extensions in CATEGORY_EXTENSIONS.items():
            with self.subTest(category=category):
                self.assertTrue(extensions)

    def test_category_folder_names_are_casefolded_and_include_others(self):
        self.assertIn("documents", CATEGORY_FOLDER_NAMES)
        self.assertIn("others", CATEGORY_FOLDER_NAMES)
        self.assertEqual(len(CATEGORY_FOLDER_NAMES), len(CATEGORY_EXTENSIONS) + 1)

    def test_duplicate_extension_is_rejected(self):
        bad = {"A": frozenset({".x"}), "B": frozenset({".x"})}
        with self.assertRaises(ValueError):
            build_extension_lookup(bad)

    def test_malformed_extension_is_rejected(self):
        for bad_ext in ("pdf", ".PDF"):
            with self.subTest(ext=bad_ext):
                with self.assertRaises(ValueError):
                    build_extension_lookup({"A": frozenset({bad_ext})})


if __name__ == "__main__":
    unittest.main()
