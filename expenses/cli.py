"""Command-line interface: python -m expenses [--file PATH] {add,list,report,budget,import}."""

import argparse
import sys
from datetime import date
from pathlib import Path

from expenses import __version__, budgets, importer, report, storage
from expenses.models import Expense, normalise_category, parse_amount, parse_date

DEFAULT_FILE = Path("expenses.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expenses", description="Track your spending.")
    parser.add_argument(
        "--file", type=Path, default=DEFAULT_FILE, help="CSV file to use (default: expenses.csv)"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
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

    bud = commands.add_parser("budget", help="set or show monthly budgets per category")
    budget_actions = bud.add_subparsers(dest="action", required=True)
    bud_set = budget_actions.add_parser("set", help="set the monthly budget for a category")
    bud_set.add_argument("category", help="e.g. groceries")
    bud_set.add_argument("amount", help="e.g. 400")
    budget_actions.add_parser("list", help="show every budget")

    imp = commands.add_parser("import", help="add the debits from a bank statement CSV")
    imp.add_argument("statement", type=Path, help="the bank statement CSV file")
    imp.add_argument("--bank", choices=sorted(importer.BANKS), required=True, help="its format")
    imp.add_argument("--dry-run", action="store_true", help="show what would be imported")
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
    warn_if_over_budget(args.file, expense)


def warn_if_over_budget(path: Path, expense: Expense) -> None:
    """Print a warning if the expense's category is now over budget for its month."""
    budget = budgets.load(budgets.path_for(path)).get(expense.category)
    if budget is None:
        return
    month = report.month_key(expense.date)
    spent = report.month_spent(storage.load(path), month, expense.category)
    if spent > budget:
        print(
            f"warning: {expense.category} is {spent - budget:,.2f} over its "
            f"{budget:,.2f} budget for {month} (spent {spent:,.2f}).",
            file=sys.stderr,
        )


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
        return
    totals = report.totals_by_category(expenses)
    # Budgets are monthly, so they only apply to a single-month report.
    month_budgets = budgets.load(budgets.path_for(args.file)) if args.month else {}
    if args.category:
        wanted = normalise_category(args.category)
        month_budgets = {c: b for c, b in month_budgets.items() if c == wanted}
    if month_budgets:
        print(report.format_budget_table(totals, month_budgets))
    else:
        print(report.format_table(totals, "Category"))


def cmd_budget(args: argparse.Namespace) -> None:
    path = budgets.path_for(args.file)
    if args.action == "set":
        category = normalise_category(args.category)
        amount = parse_amount(args.amount)
        budgets.set_budget(path, category, amount)
        print(f"Budget for {category} set to {amount:,.2f} a month.")
    else:
        current = budgets.load(path)
        print(report.format_table(current, "Category") if current else "No budgets set.")


def cmd_import(args: argparse.Namespace) -> None:
    existing = storage.load(args.file)
    incoming = importer.BANKS[args.bank](args.statement)
    new = importer.new_only(existing, incoming)
    for e in new:
        print(f"{e.date}  {e.amount:>9,.2f}  {e.category:<14} {e.note}")
    if not args.dry_run and new:
        storage.save(args.file, existing + new)
    verb = "Would import" if args.dry_run else "Imported"
    skipped = len(incoming) - len(new)
    print(f"{verb} {len(new)} expense(s), skipped {skipped} already present.")


COMMANDS = {
    "add": cmd_add,
    "list": cmd_list,
    "report": cmd_report,
    "budget": cmd_budget,
    "import": cmd_import,
}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
