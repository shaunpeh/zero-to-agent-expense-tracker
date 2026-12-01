# Expense Tracker

A small command-line expense tracker. Expenses live in a plain CSV file
(`date,amount,category,note`), so you can open them in any spreadsheet too.

It uses only the Python standard library (Python 3.12+).

## Run it

From this folder:

```bash
# Try it on the sample data
python -m expenses --file data/sample.csv list
python -m expenses --file data/sample.csv list --month 2026-11 --category groceries
python -m expenses --file data/sample.csv report
python -m expenses --file data/sample.csv report --by month

# Track your own expenses (stored in expenses.csv by default)
python -m expenses add 4.50 coffee --note "Flat white"
python -m expenses add 82.10 groceries --date 2026-12-01
```

Run `python -m expenses --help` (or `add --help`, etc.) for every option.

## Test it

With [uv](https://docs.astral.sh/uv/):

```bash
uv run pytest
```

Or with a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install pytest
pytest
```

## Project layout

```
expenses/
  models.py    the Expense dataclass and input parsing
  storage.py   reading and writing the CSV file
  report.py    filtering and totals by category or month
  cli.py       the command-line interface (argparse)
tests/         pytest tests
data/          sample data
```
