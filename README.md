# Smart File Organizer

A small, safe command-line tool that sorts the files in a folder into category
folders (**Documents, Images, Videos, Audio, Archives, Code, Others**) based on
their extensions.

- **Safe by design:** never deletes or overwrites a file; same-named files become `name (1).ext`.
- **Preview first:** `--dry-run` shows exactly what would happen and changes nothing.
- **Auditable:** every action is written to a log file.
- **Zero dependencies:** Python standard library only.
- **Tested:** 84 automated tests, including end-to-end runs of the real command.

## Demo

Given this messy folder:

```
IMG_2041.jpg   PHOTO.JPG   notes.TXT   resume_final_v3.pdf   backup.tar.gz
app.py   index.html   lecture.mp4   song.mp3   README   mystery.xyz   old_subfolder/
```

Preview, then run:

```console
$ python -m smart_organizer sample_data --dry-run
DRY RUN: no files will be changed.

would move: IMG_2041.jpg -> Images/IMG_2041.jpg
would move: PHOTO.JPG -> Images/PHOTO.JPG
would move: backup.tar.gz -> Archives/backup.tar.gz
would move: notes.TXT -> Documents/notes.TXT
would move: README -> Others/README
...
Scanned 15 file(s). Would move 15.
  Archives: 2
  Audio: 1
  Code: 2
  Documents: 3
  Images: 3
  Others: 3
  Videos: 1
Log: /home/you/project/smart_organizer.log

$ python -m smart_organizer sample_data
moved: IMG_2041.jpg -> Images/IMG_2041.jpg
...
Scanned 15 file(s). Moved 15.
```

Later, a new `resume_final_v3.pdf` arrives and you run it again. The old one is untouched:

```console
$ python -m smart_organizer sample_data
moved: resume_final_v3.pdf -> Documents/resume_final_v3 (1).pdf  (renamed: name already taken)
```

The log records each action with a timestamp and full paths:

```text
2026-11-25 19:30:17,866 | INFO    | START directory=/tmp/demo dry_run=False
2026-11-25 19:30:17,866 | INFO    | MOVED /tmp/demo/resume_final_v3.pdf -> /tmp/demo/Documents/resume_final_v3 (1).pdf (renamed to avoid overwriting)
2026-11-25 19:30:17,866 | INFO    | DONE files=1 completed=1 failed=0 dry_run=False
```

## Setup

Requires **Python 3.9 or newer** (developed and tested on 3.12). No packages to install.

```bash
git clone <your-repo-url> smart-file-organizer
cd smart-file-organizer

# optional but recommended: an isolated environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

Run it directly:

```bash
python -m smart_organizer <directory> [options]
```

Or install a `smart-organizer` command (still no dependencies):

```bash
pip install -e .
smart-organizer <directory> [options]
```

Try it safely on generated sample data (never on your real folders first):

```bash
python scripts/make_sample_data.py          # creates ./sample_data
python -m smart_organizer sample_data --dry-run
python -m smart_organizer sample_data
```

## Usage

| Option | Meaning |
|---|---|
| `directory` | Folder to organize (required) |
| `--dry-run` | Show what would happen; change nothing |
| `--log-file PATH` | Write the activity log here (default `./smart_organizer.log` in the *current* directory) |
| `--no-log` | Do not write a log file |
| `--version`, `--help` | Version / help |

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | Fatal error (missing/unreadable folder, unsafe target); nothing was moved |
| 2 | Wrong usage (from `argparse`) |
| 3 | Finished, but some files could not be moved (listed on stderr, left in place) |

## Categories

| Category | Extensions (examples) |
|---|---|
| Documents | pdf doc docx txt md rtf odt xls xlsx csv ppt pptx |
| Images | jpg jpeg png gif bmp webp svg tiff heic |
| Videos | mp4 mkv avi mov wmv flv webm |
| Audio | mp3 wav flac aac ogg m4a |
| Archives | zip rar 7z tar gz bz2 xz |
| Code | py js ts java c cpp h cs go rs html css json xml sql sh |
| Others | everything else, files without an extension, dotfiles |

Matching ignores case (`PHOTO.JPG` is an image) and uses the **last** extension
(`backup.tar.gz` is judged by `.gz`). To change the rules, edit only
`smart_organizer/config.py`.

## Safety guarantees

1. Nothing is ever deleted. The only removal is the source of a completed move.
2. An existing file is never overwritten; the incoming file is renamed.
3. Only files directly inside the chosen folder are touched. Subfolders and symlinks are left alone.
4. Filesystem roots (`/`, `C:\`) and your home directory are refused as targets.
5. If one file fails (e.g. permission denied), the others still proceed and the failure is reported and logged.
6. Dry-run and real run use the same plan, so the preview matches what happens.
7. The log file is never organized, even if it lives inside the target folder.

## How it works

```
scanner.py      which files exist?                 (reads the folder)
categorizer.py  which category is this file?       (pure function)
mover.py        where should it go? move it safely (plan, then execute)
organizer.py    orchestrates one run, returns a result object
logger.py       audit-log setup
cli.py          arguments, printing, exit codes
config.py       the extension -> category rules
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for diagrams and data flow.

## Project structure

```
smart-file-organizer/
├── smart_organizer/      application code (8 small modules)
├── tests/                84 tests (unit, integration, end-to-end)
├── scripts/              sample-data generator, handbook builder
├── docs/                 six learning/design documents + one combined reference
├── pyproject.toml        packaging (no dependencies)
├── LICENSE               MIT
└── README.md
```

## Testing

```bash
python -m unittest discover -v
```

Tests only ever use temporary folders that are deleted automatically. Two
tests use real file permissions and are skipped when running as root; run the
suite as a normal user to include them. Details: [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md).

## Documentation (for learning)

| Read this | To learn |
|---|---|
| [`docs/PROJECT_SPECIFICATION.md`](docs/PROJECT_SPECIFICATION.md) | What is built, requirements, scope, limits |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | How the pieces fit together |
| [`docs/LEARNING_GUIDE.md`](docs/LEARNING_GUIDE.md) | Every Python concept used, with exercises |
| [`docs/LOGIC_AND_DESIGN_DECISIONS.md`](docs/LOGIC_AND_DESIGN_DECISIONS.md) | *Why* each choice was made |
| [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md) | How and what is tested |

## Known limitations

- Not recursive: nested folders are left as they are.
- Judges by extension only, not file content.
- No undo command; the log is your record of what moved where.
- `--dry-run` cannot predict permission errors.
- Tested on Linux with Python 3.12. Windows and macOS behaviour is designed for (via `pathlib`) but not tested here.

## License

MIT, see [`LICENSE`](LICENSE).
