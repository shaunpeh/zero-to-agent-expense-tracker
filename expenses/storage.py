"""Reading and writing expenses as CSV."""

import csv
from pathlib import Path

from expenses.models import Expense, normalise_category, parse_amount, parse_date

FIELDS = ["date", "amount", "category", "note"]
REQUIRED = ["date", "amount", "category"]


def load(path: Path) -> list[Expense]:
    """Read every expense from a CSV file. A missing file means no expenses yet."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        check_columns(path, reader.fieldnames, REQUIRED)
        expenses = []
        for row in reader:
            check_row(path, reader.line_num, row, REQUIRED)
            expenses.append(_from_row(row))
        return expenses


def check_columns(path: Path, header: list[str] | None, required: list[str]) -> None:
    """Raise ValueError if the CSV header lacks a required column. An empty file is fine."""
    if header is None:
        return
    missing = [name for name in required if name not in header]
    if missing:
        raise ValueError(f"{path}: missing column(s): {', '.join(missing)}")


def check_row(path: Path, line: int, row: dict[str, str | None], required: list[str]) -> None:
    """Raise ValueError if a row is too short to have a value for every required column."""
    # DictReader fills the fields of a short row with None.
    missing = [name for name in required if row.get(name) is None]
    if missing:
        raise ValueError(f"{path}, line {line}: missing value(s) for {', '.join(missing)}")


def save(path: Path, expenses: list[Expense]) -> None:
    """Write all expenses to a CSV file, oldest first, replacing what was there."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for expense in sorted(expenses, key=lambda e: e.date):
            writer.writerow(_to_row(expense))


def add(path: Path, expense: Expense) -> None:
    """Add one expense to the file."""
    save(path, load(path) + [expense])


def _from_row(row: dict[str, str]) -> Expense:
    return Expense(
        date=parse_date(row["date"]),
        amount=parse_amount(row["amount"]),
        category=normalise_category(row["category"]),
        note=row.get("note") or "",
    )


def _to_row(expense: Expense) -> dict[str, str]:
    return {
        "date": expense.date.isoformat(),
        "amount": str(expense.amount),
        "category": expense.category,
        "note": expense.note,
    }
