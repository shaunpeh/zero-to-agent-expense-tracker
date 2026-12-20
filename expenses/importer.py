"""Turning a bank statement CSV into expenses."""

import csv
import re
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from expenses.models import Expense, parse_amount
from expenses.storage import check_columns, check_row

UNCATEGORISED = "uncategorised"

# Keyword -> category, checked in order against the description; first match wins.
# Keywords match whole words only, ignoring case, so RENT doesn't match CURRENT.
RULES: list[tuple[str, str]] = [
    ("WOOLWORTHS", "groceries"),
    ("COLES", "groceries"),
    ("RENT", "rent"),
    ("COFFEE", "coffee"),
    ("OPAL", "transport"),
]

SIMPLE_FIELDS = ["Transaction Date", "Description", "Debit"]


def categorise(description: str) -> str:
    """The category of the first rule whose keyword appears as a word in the description."""
    for keyword, category in RULES:
        if re.search(rf"\b{re.escape(keyword)}\b", description, re.IGNORECASE):
            return category
    return UNCATEGORISED


def parse_simple(path: Path) -> list[Expense]:
    """Read a statement with Transaction Date (DD/MM/YYYY), Description, Debit and Credit columns.

    Each debit becomes an expense; credits (rows whose debit is blank or zero) are skipped.
    """
    if not path.exists():
        raise ValueError(f"{path}: no such file")
    # utf-8-sig drops the byte-order mark that Excel and some banks put at the start.
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        check_columns(path, reader.fieldnames, SIMPLE_FIELDS)
        expenses = []
        for row in reader:
            line = reader.line_num
            check_row(path, line, row, SIMPLE_FIELDS)
            if _no_debit(row["Debit"]):
                continue
            description = row["Description"].strip()
            try:
                amount = parse_amount(row["Debit"])
            except ValueError as error:
                raise ValueError(f"{path}, line {line}: {error}") from None
            expenses.append(
                Expense(
                    date=_parse_day_first(path, line, row["Transaction Date"]),
                    amount=amount,
                    category=categorise(description),
                    note=description,
                )
            )
        return expenses


def _no_debit(text: str) -> bool:
    """True for a blank or zero Debit, which banks use for credit rows."""
    cleaned = text.strip().removeprefix("$").replace(",", "")
    try:
        return Decimal(cleaned or "0") == 0
    except InvalidOperation:
        return False  # not a number: let parse_amount report it


def _parse_day_first(path: Path, line: int, text: str) -> date:
    try:
        return datetime.strptime(text.strip(), "%d/%m/%Y").date()
    except ValueError:
        raise ValueError(
            f"{path}, line {line}: not a valid date (use DD/MM/YYYY): {text!r}"
        ) from None


BANKS: dict[str, Callable[[Path], list[Expense]]] = {"simple": parse_simple}


def new_only(existing: Iterable[Expense], incoming: Iterable[Expense]) -> list[Expense]:
    """The incoming expenses that aren't already in existing, matched on date and amount.

    Notes and categories are ignored, since expenses typed in by hand have their own.
    Each existing expense matches at most one incoming one, so repeats are kept.
    """
    unmatched = Counter((e.date, e.amount) for e in existing)
    result = []
    for expense in incoming:
        key = (expense.date, expense.amount)
        if unmatched[key]:
            unmatched[key] -= 1
        else:
            result.append(expense)
    return result
