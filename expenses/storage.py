"""Reading and writing expenses as CSV."""

import csv
from pathlib import Path

from expenses.models import Expense, normalise_category, parse_amount, parse_date

FIELDS = ["date", "amount", "category", "note"]


def load(path: Path) -> list[Expense]:
    """Read every expense from a CSV file. A missing file means no expenses yet."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return [_from_row(row) for row in csv.DictReader(f)]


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
