"""Command-line interface: python -m expenses [--file PATH] {add,list,report}."""

import argparse
import sys
from datetime import date
from pathlib import Path

from expenses import report, storage
from expenses.models import Expense, normalise_category, parse_amount, parse_date

DEFAULT_FILE = Path("expenses.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expenses", description="Track your spending.")
    parser.add_argument(
        "--file", type=Path, default=DEFAULT_FILE, help="CSV file to use (default: expenses.csv)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="record a new expense")
    add.add_argument("amount", help="e.g. 12.50")
    add.add_argument("category", help="e.g. groceries")
    add.add_argument("--note", default="", help="optional description")
    add.add_argument("--date", help="YYYY-MM-DD (default: today)")

    lst = commands.add_parser("list", help="show expenses")
    add_filters(lst)

    rep = commands.add_parser("report", help="show totals")
    rep.add_argument("--by", choices=["category", "month"], default="category")
    add_filters(rep)
    return parser


def add_filters(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--month", help="only this month, YYYY-MM")
    parser.add_argument("--category", help="only this category")


def load_filtered(args: argparse.Namespace) -> list[Expense]:
    expenses = storage.load(args.file)
    return report.filter_expenses(expenses, month=args.month, category=args.category)


def cmd_add(args: argparse.Namespace) -> None:
    expense = Expense(
        date=parse_date(args.date) if args.date else date.today(),
        amount=parse_amount(args.amount),
        category=normalise_category(args.category),
        note=args.note,
    )
    storage.add(args.file, expense)
    print(f"Added {expense.amount:,.2f} to {expense.category} on {expense.date}.")


def cmd_list(args: argparse.Namespace) -> None:
    expenses = load_filtered(args)
    if not expenses:
        print("No expenses found.")
        return
    for e in expenses:
        print(f"{e.date}  {e.amount:>9,.2f}  {e.category:<14} {e.note}")


def cmd_report(args: argparse.Namespace) -> None:
    expenses = load_filtered(args)
    if args.by == "month":
        print(report.format_table(report.totals_by_month(expenses), "Month"))
    else:
        print(report.format_table(report.totals_by_category(expenses), "Category"))


COMMANDS = {"add": cmd_add, "list": cmd_list, "report": cmd_report}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
