"""Reading and writing monthly budgets per category as CSV."""

import csv
from decimal import Decimal
from pathlib import Path

from expenses.models import normalise_category, parse_amount
from expenses.storage import check_columns, check_row

FIELDS = ["category", "amount"]


def path_for(expenses_path: Path) -> Path:
    """The budgets file that goes with an expenses file: expenses.csv -> expenses-budgets.csv."""
    return expenses_path.with_name(f"{expenses_path.stem}-budgets.csv")


def load(path: Path) -> dict[str, Decimal]:
    """Read every budget from a CSV file. A missing file means no budgets yet."""
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        check_columns(path, reader.fieldnames, FIELDS)
        budgets = {}
        for row in reader:
            check_row(path, reader.line_num, row, FIELDS)
            budgets[normalise_category(row["category"])] = parse_amount(row["amount"])
        return budgets


def save(path: Path, budgets: dict[str, Decimal]) -> None:
    """Write all budgets to a CSV file, sorted by category, replacing what was there."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for category, amount in sorted(budgets.items()):
            writer.writerow({"category": category, "amount": str(amount)})


def set_budget(path: Path, category: str, amount: Decimal) -> None:
    """Set (or replace) the monthly budget for one category."""
    budgets = load(path)
    budgets[normalise_category(category)] = amount
    save(path, budgets)
