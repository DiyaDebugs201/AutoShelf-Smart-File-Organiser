# Project Specification: Smart File Organizer

**Version:** 1.0.0 | **Status:** Complete | **Timeline:** Nov 18 - Nov 21, 2026

## 1. Problem statement

Folders such as Downloads accumulate hundreds of mixed files. Finding anything
is slow, and sorting by hand is tedious and error-prone. Given a folder path,
the tool classifies each file by extension and moves it into a category
subfolder, never losing or overwriting data, letting the user preview first, and
keeping a log of what it did.

## 2. Real-world scenarios

| Scenario | What the tool does |
|---|---|
| Downloads folder with 400 mixed files | Sorts into Documents / Images / Videos / ... |
| Phone photo export mixed with videos | Separates Images and Videos |
| Client sends a zip dump of files | Quick first-pass sort before manual review |
| Two files named `report.pdf` from different sources | Keeps both (second becomes `report (1).pdf`) |
| User is nervous about moving files | `--dry-run` shows the plan without touching anything |
| Run again next month on the same folder | Only new files are moved; earlier ones are untouched |
| One file is locked or read-only | That file is reported and skipped; the rest are sorted |
| Something looks wrong afterwards | The log lists every move with full paths |

## 3. Functional requirements and where they live

| ID | The system shall... | Module | Tests |
|---|---|---|---|
| F1 | accept a directory path from the command line | `cli` | `test_cli`, `test_end_to_end` |
| F2 | list the regular files directly inside that directory | `scanner` | `test_scanner` |
| F3 | determine each file's category from its extension, case-insensitively | `categorizer`, `config` | `test_categorizer` |
| F4 | support Documents, Images, Videos, Audio, Archives, Code, Others | `config` | `test_categorizer` |
| F5 | place unknown/missing extensions in "Others" | `categorizer` | `test_categorizer` |
| F6 | create category folders automatically when needed | `mover` | `test_mover`, `test_cli` |
| F7 | move files into their category folder | `mover` | `test_mover`, `test_organizer` |
| F8 | never overwrite an existing file; rename the newcomer instead | `mover` | `test_mover`, `test_organizer` (25-run and 300-file tests) |
| F9 | provide a dry-run mode that changes nothing | `organizer`, `cli` | `test_organizer`, `test_cli`, `test_end_to_end` |
| F10 | log every action and error to a log file | `logger`, `organizer` | `test_logger`, `test_organizer`, `test_cli` |
| F11 | report permission, missing-directory and other filesystem errors clearly | `organizer`, `cli` | `test_organizer` (real + simulated), `test_cli` |
| F12 | provide automated tests and documentation | `tests/`, `docs/` | whole suite |

## 4. Non-functional requirements

| ID | Requirement | How we meet it |
|---|---|---|
| N1 | **Safety:** never delete or overwrite user data | No delete calls; collision-safe naming; dry-run; unsafe-target refusal; 300-file no-data-loss test |
| N2 | **Portability:** Windows, macOS, Linux | `pathlib`; ASCII console output; UTF-8 log. *(Tested on Linux only.)* |
| N3 | **Maintainability:** readable, modular code | One job per module; rules in one config file; docstrings explain *why* |
| N4 | **Testability:** verify without touching real folders | Temp directories only; shared helpers |
| N5 | **No dependencies:** standard library only | `pathlib`, `shutil`, `logging`, `argparse`, `unittest`, `dataclasses`, `collections` |
| N6 | **Transparent failures:** no silent exception swallowing | Expected OS errors are reported + logged; unexpected bugs propagate |
| N7 | **Reproducible behaviour:** same input, same output | Sorted scan order, deterministic collision numbering |

## 5. Command-line reference

```
smart_organizer DIRECTORY [--dry-run] [--log-file PATH | --no-log] [--version] [--help]
```

| Exit code | Meaning |
|---|---|
| 0 | Success |
| 1 | Fatal error; nothing moved |
| 2 | Usage error |
| 3 | Finished with some per-file failures |

## 6. Behavioural rules

1. Only regular files directly inside the chosen folder are processed.
2. Subfolders and symlinks are left untouched.
3. Hidden files (e.g. `.gitignore`) are processed; having no extension, they go to "Others".
4. `archive.tar.gz` is judged by its last suffix `.gz`, so it goes to Archives.
5. A name collision renames the **incoming** file: `name (1).ext`, `name (2).ext`, using the first free number.
6. Plain files named like a category folder (any letter case) are filed first, under Others, so the real folder can be created.
7. Filesystem roots and the user's home directory are refused as targets.
8. The log file is never organized.
9. The default log is `./smart_organizer.log` in the *current working directory*, appended to on each run.

## 7. Out of scope (deliberately)

- GUI or web frontend (CLI only).
- Recursive organizing of nested subfolders.
- Content-based detection (reading file headers).
- Undo/rollback command (the log is the audit trail).
- Custom categories from a config file at runtime (edit `config.py` instead).
- Deduplicating files by content.

## 8. Known limitations

- A tiny time gap exists between "choose a free name" and "move" (decision D12).
- `--dry-run` cannot predict permission errors.
- A file literally named `Others` cannot be moved into a folder called `Others`; it is reported as a failure and left in place (D17).
- Pointing the tool at an already-organized category folder (e.g. `Documents/`) would create `Documents/Documents/...`; harmless but pointless.
- Double extensions are cosmetically split (`a.tar (1).gz`).

## 9. Completion criteria (all met)

| Day | Done when |
|---|---|
| 1 | Tool prints each file's category; scanning and categorization tested |
| 2 | Files really sorted; duplicates preserved; dry-run verified to change nothing |
| 3 | Logging, per-file error handling, safety guards, edge cases (D15-D21) |
| 4 | Full suite green (84 tests), README complete, packaging works, ready for GitHub |
