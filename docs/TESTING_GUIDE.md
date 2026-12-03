# Testing Guide

**Total: 84 tests.** All pass. Run as root, 2 are skipped (they need real file
permissions); run as a normal user and all 84 run. Takes about one second.

## How to run

```bash
python -m unittest discover -v                    # everything
python -m unittest tests.test_organizer           # one file
python -m unittest tests.test_organizer.PerFileFailureTests   # one class
python -W error::ResourceWarning -m unittest discover          # also fail on leaked file handles
```
Run from the project root. Nothing to install.

## The safety rule

Tests **never** touch real folders. Every test needing files uses a
`tempfile.TemporaryDirectory()`, deleted automatically afterwards (even when
the test fails, via `addCleanup`). The shared base class is
`tests/helpers.TempDirTestCase`, which gives each test `self.root` and
`self.make("sub/file.txt", "content")`.

## Layers

| Layer | Style | Files |
|---|---|---|
| Pure logic | direct assertions, no disk | `test_categorizer` |
| Filesystem effects | temp directories + snapshots | `test_scanner`, `test_mover` |
| Use case | result objects, mocks, logs | `test_organizer`, `test_logger` |
| User-visible behaviour | call `main([...])`, capture stdout/stderr/exit code | `test_cli` |
| The real command | separate process via `subprocess` | `test_end_to_end` |

## Coverage by file

### `test_categorizer.py` (11)
Known extensions of every category (subTest x6) · case-insensitive · unknown
extension -> Others · no extension · hidden file `.gitignore` · double extension
`.tar.gz` · directory part of the path ignored · config sanity (every category
non-empty, category-name set casefolded and includes Others) · duplicate
extension rejected · malformed extension (`pdf`, `.PDF`) rejected.

### `test_scanner.py` (7)
Empty directory · sorted result · subfolders and contents ignored · hidden and
extensionless files included · missing directory -> `FileNotFoundError` · a file
instead of a directory -> `NotADirectoryError` · symlinks skipped.

### `test_mover.py` (19)
- **`unique_destination` (9):** free name unchanged · first collision `(1)` · second `(2)` · fills the first gap · no extension · hidden file · double extension · a *folder* of that name counts as taken · broken symlink counts as taken.
- **`plan_moves` (4):** correct destinations **and the disk snapshot is identical afterwards** · avoids an existing destination · clashing names planned first · empty input.
- **`execute_move` (6):** creates folder, preserves content · reuses folder · **never overwrites** · re-checks at move time (a file appearing after planning) · blocked folder name raises and loses nothing · five same-named files all survive.

### `test_logger.py` (6)
Creates missing parent folders and writes timestamped lines · appends across runs · repeated setup never duplicates lines · `None` means no file and no stderr noise · unwritable location raises `OSError` · Unicode is written correctly.

### `test_organizer.py` (17)
- **Basics (7):** dry-run changes nothing · real run moves · `exclude` works · missing directory raises · Unicode and spaces in names · log lines START/MOVED/renamed/DONE · dry-run logs `WOULD MOVE`.
- **Per-file failures (3):** one simulated failure does not stop the rest (and is logged at ERROR) · **bugs (`RuntimeError`) are not swallowed** · a file named `Others` is reported and left alone.
- **Real permissions (2, POSIX non-root only):** read-only folder -> every file fails, nothing lost · unreadable folder -> `PermissionError`.
- **Safety guards (3):** filesystem root refused · home directory refused · subfolder of home allowed.
- **Integration (2):** **300 files** across 8 types: nothing lost or altered, root left clean, second run is a no-op · **25 runs** each adding a new `report.pdf`: all 25 versions survive.

### `test_cli.py` (19)
Dry-run (snapshot unchanged, labelled output) · real run · second run is a no-op · new duplicate after a first run · subfolders untouched · empty directory · plain file named `Documents` moved aside · missing directory (exit 1, stderr only) · root refused (exit 1) · **partial failure (exit 3, `FAILED:` lines, file intact)** · symlink blocking a folder name (exit 3) · no arguments (exit 2) · `--version` · log file records the run · fatal error is logged (`ABORTED`) · log inside the target is never organized (twice) · same in dry-run · unwritable log -> warning, still organizes · `--no-log` leaves no log.

### `test_end_to_end.py` (5)
Real process: dry-run then real run · missing directory exits 1 without a traceback · `--help` lists every option · default log lands in the working directory, **not** the target · closed output pipe is quiet (3000 files, POSIX only).

## Techniques worth learning

| Technique | Where | Why |
|---|---|---|
| `subTest` | categorizer | many cases in one test, each reported separately |
| `assertRaises` | scanner, mover | prove the right exception is raised |
| **Snapshots** (`helpers.snapshot`) | dry-run, idempotence | strongest proof of "nothing changed" |
| `redirect_stdout/stderr` | cli | capture `print` output |
| `mock.patch(..., side_effect)` | organizer, cli | force a failure for one specific file |
| `assertLogs` | organizer | verify audit messages |
| `skipUnless` | permission tests | skip honestly when the environment cannot support the test |
| `addCleanup` (LIFO order) | permission tests | restore permissions before the temp dir is deleted |
| `subprocess` | end-to-end | test what the user really runs |

## Lessons learned while building the tests

1. **A failing test is information.** On Day 2 a test failed because *our assumption* was wrong (a plain file named `Documents` is moved aside, not blocking). We kept the surprising behaviour as its own test.
2. **Don't trust a skipped test.** The permission tests were skipped in a root container, so we re-ran them as user `nobody`.
3. **Tests found a real bug.** A stray `FAILED ...` line printed to the console because the logger had no handler. Fix: `NullHandler` on the package logger (Learning Guide 21).
4. **Resource warnings matter.** An unclosed pipe in a test was a real leak; `-W error::ResourceWarning` makes it fail.

## Manual testing checklist (use generated sample data only)

```bash
python scripts/make_sample_data.py
python -m smart_organizer sample_data --dry-run     # 1. nothing changes?   ls sample_data
python -m smart_organizer sample_data               # 2. folders appear, 15 files moved
python -m smart_organizer sample_data               # 3. second run: "Scanned 0"
echo new > sample_data/resume_final_v3.pdf
python -m smart_organizer sample_data               # 4. becomes "resume_final_v3 (1).pdf"
python -m smart_organizer does_not_exist; echo $?   # 5. clear error, exit code 1
python -m smart_organizer / --dry-run; echo $?      # 6. refused, exit code 1
cat smart_organizer.log                             # 7. every action recorded
```
Never point manual tests at Downloads or Desktop until you have run `--dry-run` and read the plan.

## Not tested (honest list)

- Windows and macOS runs (design uses `pathlib`, but only Linux was exercised).
- Cross-disk moves (`shutil.move` copy fallback).
- Very long paths and unusual filesystems (network shares, FAT).
- Python versions other than 3.12.
