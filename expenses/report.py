"""Totals and summaries over a list of expenses."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from expenses.models import Expense


def month_key(day: date) -> str:
    """The month an expense belongs to, as 'YYYY-MM'."""
    return f"{day.year}-{day.month:02d}"


def totals_by_category(expenses: Iterable[Expense]) -> dict[str, Decimal]:
    """Total spent per category, biggest first."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for expense in expenses:
        totals[expense.category] += expense.amount
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def totals_by_month(expenses: Iterable[Expense]) -> dict[str, Decimal]:
    """Total spent per month, in date order."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for expense in expenses:
        totals[month_key(expense.date)] += expense.amount
    return dict(sorted(totals.items()))


def format_table(totals: dict[str, Decimal], heading: str) -> str:
    """Render totals as a two-column text table with a grand total."""
    if not totals:
        return "No expenses found."
    width = max(len(heading), len("TOTAL"), *(len(k) for k in totals))
    lines = [f"{heading:<{width}}  {'Amount':>10}", "-" * (width + 12)]
    for label, amount in totals.items():
        lines.append(f"{label:<{width}}  {amount:>10,.2f}")
    lines.append("-" * (width + 12))
    lines.append(f"{'TOTAL':<{width}}  {sum(totals.values()):>10,.2f}")
    return "\n".join(lines)
