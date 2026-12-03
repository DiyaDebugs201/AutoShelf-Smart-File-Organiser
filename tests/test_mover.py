import unittest
from pathlib import Path

from smart_organizer.mover import PlannedMove, execute_move, plan_moves, unique_destination
from tests.helpers import TempDirTestCase, snapshot


class UniqueDestinationTests(TempDirTestCase):
    def test_free_name_is_unchanged(self):
        target = self.root / "report.pdf"
        self.assertEqual(unique_destination(target), target)

    def test_first_collision_gets_1(self):
        self.make("report.pdf")
        self.assertEqual(unique_destination(self.root / "report.pdf").name, "report (1).pdf")

    def test_second_collision_gets_2(self):
        self.make("report.pdf")
        self.make("report (1).pdf")
        self.assertEqual(unique_destination(self.root / "report.pdf").name, "report (2).pdf")

    def test_fills_first_free_gap(self):
        self.make("report.pdf")
        self.make("report (2).pdf")
        self.assertEqual(unique_destination(self.root / "report.pdf").name, "report (1).pdf")

    def test_no_extension(self):
        self.make("README")
        self.assertEqual(unique_destination(self.root / "README").name, "README (1)")

    def test_hidden_file(self):
        self.make(".env")
        self.assertEqual(unique_destination(self.root / ".env").name, ".env (1)")

    def test_double_extension_splits_at_last_dot(self):
        self.make("a.tar.gz")
        self.assertEqual(unique_destination(self.root / "a.tar.gz").name, "a.tar (1).gz")

    def test_a_folder_with_the_same_name_counts_as_taken(self):
        (self.root / "thing.txt").mkdir()
        self.assertEqual(unique_destination(self.root / "thing.txt").name, "thing (1).txt")

    def test_broken_symlink_counts_as_taken(self):
        link = self.root / "ghost.txt"
        try:
            link.symlink_to(self.root / "missing_target")
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not supported here")
        self.assertEqual(unique_destination(link).name, "ghost (1).txt")


class PlanMovesTests(TempDirTestCase):
    def test_plan_has_correct_destinations_and_changes_nothing(self):
        a = self.make("a.pdf")
        b = self.make("b.JPG")
        c = self.make("README")
        before = snapshot(self.root)

        plan = plan_moves(self.root, [a, b, c])

        self.assertEqual(
            [(m.source.name, m.category, m.destination) for m in plan],
            [
                ("a.pdf", "Documents", self.root / "Documents" / "a.pdf"),
                ("b.JPG", "Images", self.root / "Images" / "b.JPG"),
                ("README", "Others", self.root / "Others" / "README"),
            ],
        )
        self.assertEqual(snapshot(self.root), before)  # no folders created

    def test_plan_avoids_existing_destination_file(self):
        self.make("Documents/a.pdf", "old")
        src = self.make("a.pdf", "new")
        (move,) = plan_moves(self.root, [src])
        self.assertEqual(move.destination.name, "a (1).pdf")
        self.assertTrue(move.renamed)

    def test_files_named_like_category_folders_are_planned_first(self):
        files = sorted(self.make(n) for n in ["a.pdf", "Images", "b.mp3", "documents"])
        order = [m.source.name for m in plan_moves(self.root, files)]
        # clashing names first (case-insensitively), everyone else keeps scan order
        self.assertEqual(order, ["Images", "documents", "a.pdf", "b.mp3"])

    def test_empty_file_list_gives_empty_plan(self):
        self.assertEqual(plan_moves(self.root, []), [])


class ExecuteMoveTests(TempDirTestCase):
    def test_creates_folder_and_moves_file_with_content(self):
        src = self.make("song.mp3", "melody")
        (move,) = plan_moves(self.root, [src])
        result = execute_move(move)

        self.assertFalse(src.exists())
        self.assertEqual(result.destination, self.root / "Audio" / "song.mp3")
        self.assertEqual(result.destination.read_text(), "melody")

    def test_existing_category_folder_is_reused(self):
        self.make("Documents/old.pdf", "old")
        src = self.make("new.pdf", "new")
        execute_move(plan_moves(self.root, [src])[0])
        self.assertEqual((self.root / "Documents" / "old.pdf").read_text(), "old")
        self.assertEqual((self.root / "Documents" / "new.pdf").read_text(), "new")

    def test_never_overwrites_existing_file(self):
        self.make("Documents/a.txt", "OLD")
        src = self.make("a.txt", "NEW")
        result = execute_move(plan_moves(self.root, [src])[0])

        self.assertEqual((self.root / "Documents" / "a.txt").read_text(), "OLD")
        self.assertEqual(result.destination.name, "a (1).txt")
        self.assertEqual(result.destination.read_text(), "NEW")

    def test_rechecks_destination_at_move_time(self):
        src = self.make("a.txt", "NEW")
        (move,) = plan_moves(self.root, [src])            # plan says Documents/a.txt
        self.make("Documents/a.txt", "APPEARED LATER")    # disk changes after planning
        result = execute_move(move)

        self.assertEqual((self.root / "Documents" / "a.txt").read_text(), "APPEARED LATER")
        self.assertEqual(result.destination.name, "a (1).txt")
        self.assertTrue(result.renamed)

    def test_file_blocking_folder_name_raises_and_loses_nothing(self):
        self.make("Documents", "I am a file, not a folder")   # blocks mkdir
        src = self.make("a.pdf", "precious")
        move = PlannedMove(src, self.root / "Documents" / "a.pdf", "Documents")
        with self.assertRaises(OSError):
            execute_move(move)
        self.assertEqual(src.read_text(), "precious")

    def test_many_duplicates_all_survive(self):
        contents = {}
        for i in range(5):
            src = self.make("dup.txt", f"version {i}")
            result = execute_move(plan_moves(self.root, [src])[0])
            contents[result.destination.name] = f"version {i}"
        self.assertEqual(
            sorted(contents),
            ["dup (1).txt", "dup (2).txt", "dup (3).txt", "dup (4).txt", "dup.txt"],
        )
        for name, text in contents.items():
            self.assertEqual((self.root / "Documents" / name).read_text(), text)


if __name__ == "__main__":
    unittest.main()
