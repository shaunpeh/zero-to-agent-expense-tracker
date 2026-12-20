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
python -m expenses --file data/sample.csv report --month 2026-11   # spending against budgets

# Track your own expenses (stored in expenses.csv by default)
python -m expenses add 4.50 coffee --note "Flat white"
python -m expenses add 82.10 groceries --date 2026-12-01

# Monthly budgets per category
python -m expenses budget set groceries 400
python -m expenses budget list
```

Budgets are kept in a second CSV next to the expenses file (`expenses.csv` uses
`expenses-budgets.csv`; `data/sample.csv` uses `data/sample-budgets.csv`). Each
budget applies to every month. When an expense you add puts its category over
budget for that expense's month, `add` prints a warning, but still saves the
expense. `report --month YYYY-MM` shows each category's budget and how much is
left. Its TOTAL row adds up only the categories that have a budget, so its
Spent, Budget and Left can be compared directly; the ALL SPENDING row below it
is everything spent that month.

### Import a bank statement

```bash
python -m expenses import statement.csv --bank simple --dry-run   # show what would be added
python -m expenses import statement.csv --bank simple
```

`--bank simple` reads a statement with `Transaction Date` (DD/MM/YYYY), `Description`,
`Debit` and `Credit` columns, like `data/sample-statement.csv`. Each debit becomes an expense,
with the bank's description as its note. Credits (salary, refunds), whose Debit is blank or
zero, are skipped. The category comes from whole-word keywords in the description (for
example `WOOLWORTHS` is groceries), and is
`uncategorised` when no keyword matches. A debit is skipped when the expenses file already
has an expense with the same date and amount, so expenses you typed in yourself aren't added
twice and importing the same statement again adds nothing.

Run `python -m expenses --help` (or `add --help`, etc.) for every option, and
`python -m expenses --version` to see which version you have.

## When a file is wrong

If a row in an expenses or budgets CSV is missing a value, or a column is missing from the
header, the command stops with one line naming the file and the row, and exits with code 1:

```
error: expenses.csv, line 2: missing value(s) for category
```

Fix the row in any text editor or spreadsheet, then run the command again.

## MCP server

`mcp_server.py` is a small, read-only [MCP](https://modelcontextprotocol.io) server over an
expenses CSV, for AI tools such as Claude Code. It needs [uv](https://docs.astral.sh/uv/), which
installs its one dependency (`mcp`) for the script alone:

```bash
uv run mcp_server.py data/sample.csv
```

`.mcp.json` registers it for Claude Code at project scope (made with
`claude mcp add --scope project expenses -- uv run mcp_server.py data/sample.csv`).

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
  budgets.py   reading and writing monthly budgets per category
  report.py    filtering, totals by category or month, and budget tables
  cli.py       the command-line interface (argparse)
tests/         pytest tests
data/          sample data
```
