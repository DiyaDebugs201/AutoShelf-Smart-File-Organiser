# Architecture

## 1. Guiding idea: separate "what", "which", "do", and "present"

| Question | Module | Pure? | Touches disk? |
|---|---|---|---|
| What are the rules? | `config.py` | data | no |
| What files exist? | `scanner.py` | no | reads |
| Which category is this file? | `categorizer.py` | **yes** | **no** |
| Where should it go, and move it safely | `mover.py` | planning reads, executing writes | yes |
| Run the whole job, collect results | `organizer.py` | no | via `mover` |
| Keep an audit trail | `logger.py` | no | writes the log file |
| Arguments, printing, exit codes | `cli.py` | no | via others |
| `python -m` entry, pipe handling | `__main__.py` | no | no |

"Pure" means the result depends only on the input and nothing outside changes.
Pure functions are the easiest to test.

## 2. Folder structure

```
smart-file-organizer/
├── smart_organizer/
│   ├── __init__.py       version + NullHandler on the package logger
│   ├── __main__.py       python -m smart_organizer; quiet BrokenPipe handling
│   ├── config.py         extension -> category rules, category-name set
│   ├── scanner.py        scan_directory()
│   ├── categorizer.py    categorize()
│   ├── mover.py          PlannedMove, unique_destination, plan_moves, execute_move
│   ├── organizer.py      organize(), RunResult, Failure, safety guard
│   ├── logger.py         setup_logging(), close_logging()
│   └── cli.py            build_parser(), main(), exit codes
├── tests/                unit + integration + end-to-end (84 tests)
├── scripts/              make_sample_data.py, build_handbook.py
├── docs/                 six documents + combined reference
├── pyproject.toml, LICENSE, README.md, .gitignore
```

## 3. Dependency direction (arrows point at what is imported)

```
__main__ ──► cli ──► organizer ──► scanner
              │          │
              │          └──────► mover ──► categorizer ──► config
              │                      └────────────────────► config
              └──► logger
```

Dependencies only flow one way: no circular imports. Lower layers never import
`cli`, so they are reusable (e.g. from another script or a future GUI).

## 4. Data flow of one run

```
python -m smart_organizer ./Downloads [--dry-run] [--log-file F | --no-log]
        │
        ▼
 cli.main()  parse args ─► setup_logging(log_path)   (warn + continue if unwritable)
        │
        ▼
 organizer.organize(directory, dry_run, exclude=[log_path])
   1. check_target_is_safe()         refuse "/" and home          ── raises UnsafeTargetError
   2. scan_directory()               regular files only           ── raises FileNotFoundError, PermissionError, ...
   3. drop excluded files (the log)
   4. plan_moves()                   order clashing names first; for each file:
         categorize(file) ─► "Documents"
         unique_destination(dir/Documents/name) ─► first free name      (reads only)
   5. for each PlannedMove:
         dry_run?  ─► record "WOULD MOVE", continue
         else      ─► execute_move():
                         mkdir(parents, exist_ok)
                         unique_destination() again   (disk may have changed)
                         shutil.move()
                      OSError ─► Failure(move, error), log ERROR, continue
   6. return RunResult(planned, completed, failures)
        │
        ▼
 cli prints lines + summary (failures to stderr) ─► exit 0 / 3
 (fatal errors from steps 1-2 ─► log ABORTED, print Error, exit 1)
        │
        ▼
 close_logging()
```

**The core safety design:** a single plan feeds both dry-run and the real run,
and only `execute_move` can change the disk.

## 5. Error-handling contract

| Kind | Example | Raised by | Handled by | Result |
|---|---|---|---|---|
| Fatal, expected | folder missing/unreadable, unsafe target | `scanner`, `organizer` | `cli._run` | `Error:` on stderr, exit 1 |
| Per-file, expected | permission denied on one move | `mover.execute_move` | `organizer.organize` | collected in `failures`, exit 3 |
| Bug | `RuntimeError`, `TypeError`, ... | anywhere | **nobody** | traceback (loud on purpose) |
| Log unwritable | log path not creatable | `logger.setup_logging` | `cli.main` | warning, continue without log |
| Output pipe closed | `\| head` | `print` in `cli` | `__main__.run` | silent exit |

Rule: low-level code *raises*, the layer that knows what to do *decides*.

## 6. Logging architecture

- Every module uses `logging.getLogger(__name__)`, i.e. children of `"smart_organizer"`.
- Only `logger.py` attaches handlers. Records propagate up to the `smart_organizer` logger, which has either a `FileHandler` (timestamped lines) or a `NullHandler`.
- User-facing output is `print` in `cli.py`; the log is a separate, permanent record with full absolute paths.
- Levels: `INFO` (START, MOVED, WOULD MOVE, DONE) and `ERROR` (FAILED, ABORTED).

## 7. How to extend

| Want to... | Change only... |
|---|---|
| Add a file type | the right set in `config.py` (tests check for duplicates) |
| Add a category | a new key in `CATEGORY_EXTENSIONS` (it appears everywhere automatically) |
| Add a CLI option | `build_parser()` plus use it in `_run()` |
| Recurse into subfolders | `scanner.scan_directory` (plus decide about category folders; see D23) |
| Add an undo feature | read the log or record `RunResult.completed`, then reverse the moves |

## 8. Technology choices (reasoning in LOGIC_AND_DESIGN_DECISIONS.md)

| Need | Choice | Why |
|---|---|---|
| Paths | `pathlib` | OS-independent, readable |
| Rules | dict of frozensets, inverted to a lookup | O(1) lookup, one place to edit |
| Moving | `shutil.move` after a free-name check | works across disks; we prevent overwrites ourselves |
| Results | frozen `dataclass`es | named fields, immutable, no framework |
| CLI | `argparse` | standard library, automatic `--help` |
| Logs | `logging` | standard, levels, handlers |
| Tests | `unittest` + `unittest.mock` + `subprocess` | zero dependencies |
