# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A command-line expense tracker that uses only the Python standard library (Python 3.12+, no runtime dependencies). Expenses are stored in a plain CSV file (`date,amount,category,note`). pytest is the only dev dependency.

## Commands

```bash
uv run pytest                                   # all tests (or plain `pytest` inside a venv with pytest installed)
uv run pytest tests/test_report.py              # one file
uv run pytest tests/test_cli.py::test_add_then_list   # one test

python -m expenses --file data/sample.csv list|report|add|budget ...   # run against the sample data
```

Run the CLI from the repo root. Leaving out `--file` reads and writes `./expenses.csv`, which is gitignored personal data, so pass `--file` (the sample data or a temp path) when trying things out. pytest is set up in `pyproject.toml` (`testpaths = ["tests"]`, `pythonpath = ["."]`), so no install step is needed.

There is no linter or formatter configured.

## Architecture

Data moves in one direction: `cli.py` → `storage.py` / `budgets.py` (CSV I/O) → `report.py` (pure functions that filter, total and format) → printed by `cli.py`.

- **`models.py`**: the frozen `Expense` dataclass and the parsers `parse_amount`, `parse_date` and `normalise_category`. Every value from user input or CSV goes through these: amounts become `Decimal` rounded to 2 places (must be positive, `$` and `,` are stripped), and categories are stored lower-case. These parsers raise `ValueError` with a message meant for the user.
- **Error handling**: `cli.main()` catches `ValueError`, prints `error: <message>` to stderr and returns exit code 1. To report bad input, raise `ValueError` with a clear message; don't print and exit.
- **Storage**: both `storage.save` and `budgets.save` rewrite the whole file. `storage.add` loads everything, appends and saves, sorted by date. A missing file counts as empty.
- **Budgets**: kept in a second CSV beside the expenses file, named by `budgets.path_for()` (`foo.csv` → `foo-budgets.csv`). Each budget is a per-category monthly amount that applies to every month. Budgets show up in `report` only when `--month` is given. `add` prints an over-budget warning to stderr but still saves the expense.
- **Months** are `'YYYY-MM'` strings (`report.month_key`). `report.month_range` returns a half-open `[start, next_month_start)` range, and December, which rolls over into the next year, has been a bug before (see git history and `tests/test_report.py`).
- Commands are sent through the `COMMANDS` dict in `cli.py`. A new subcommand needs a parser in `build_parser()`, a `cmd_*` function and an entry in that dict.

## Tests

CLI tests call `main([...argv])` directly and check its return code and `capsys` output, using a `tmp_path` CSV. Use the same pattern rather than running subprocesses. If you change user-facing behaviour, also update the examples in README.md.
