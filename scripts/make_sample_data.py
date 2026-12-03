"""Build a throwaway 'messy folder' for safe manual testing.

Usage:  python scripts/make_sample_data.py [target_dir]
Default target is ./sample_data (git-ignored). Existing files are never
overwritten, so re-running is harmless.
"""

from __future__ import annotations

import sys
from pathlib import Path

SAMPLE_FILES = [
    "resume_final_v3.pdf", "notes.TXT", "budget.xlsx",
    "IMG_2041.jpg", "PHOTO.JPG", "logo.svg",
    "lecture.mp4", "song.mp3",
    "project.zip", "backup.tar.gz",
    "app.py", "index.html",
    "README", ".gitignore", "mystery.xyz",
]


def make_sample_data(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in SAMPLE_FILES:
        path = target / name
        if not path.exists():
            path.write_text(f"sample content for {name}\n")
    (target / "old_subfolder").mkdir(exist_ok=True)
    nested = target / "old_subfolder" / "nested.pdf"
    if not nested.exists():
        nested.write_text("nested file, must be ignored by the scanner\n")


if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sample_data")
    make_sample_data(destination)
    print(f"Sample data ready in: {destination.resolve()}")
