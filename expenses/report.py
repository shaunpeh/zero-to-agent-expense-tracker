"""Totals and summaries over a list of expenses."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from expenses.models import Expense


def month_key(day: date) -> str:
    """The month an expense belongs to, as 'YYYY-MM'."""
    return f"{day.year}-{day.month:02d}"


def month_range(month: str) -> tuple[date, date]:
    """The first day of a 'YYYY-MM' month and the first day of the month after it."""
    try:
        year, mon = (int(part) for part in month.split("-"))
        start = date(year, mon, 1)
    except ValueError:
        raise ValueError(f"not a valid month (use YYYY-MM): {month!r}") from None
    end = date(year + mon // 12, mon % 12 + 1, 1)
    return start, end


def filter_expenses(
    expenses: Iterable[Expense], month: str | None = None, category: str | None = None
) -> list[Expense]:
    """Keep only the expenses in the given month and/or category."""
    result = list(expenses)
    if month:
        start, end = month_range(month)
        result = [e for e in result if start <= e.date < end]
    if category:
        result = [e for e in result if e.category == category.strip().lower()]
    return result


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


def month_spent(expenses: Iterable[Expense], month: str, category: str) -> Decimal:
    """Total spent in one category during one 'YYYY-MM' month."""
    return sum(
        (e.amount for e in filter_expenses(expenses, month=month, category=category)), Decimal()
    )


def format_budget_table(totals: dict[str, Decimal], budgets: dict[str, Decimal]) -> str:
    """Render spending against budgets: Category, Spent, Budget, Left (negative when over)."""
    categories = list(totals) + sorted(c for c in budgets if c not in totals)
    if not categories:
        return "No expenses found."
    width = max(len("Category"), len("TOTAL"), *(len(c) for c in categories))
    rule = "-" * (width + 36)
    lines = [f"{'Category':<{width}}  {'Spent':>10}  {'Budget':>10}  {'Left':>10}", rule]
    for category in categories:
        spent = totals.get(category, Decimal())
        budget = budgets.get(category)
        if budget is None:
            lines.append(f"{category:<{width}}  {spent:>10,.2f}  {'-':>10}  {'-':>10}")
        else:
            left = budget - spent
            line = f"{category:<{width}}  {spent:>10,.2f}  {budget:>10,.2f}  {left:>10,.2f}"
            lines.append(line + ("  OVER" if left < 0 else ""))
    lines.append(rule)
    total_spent = sum(totals.values(), Decimal())
    total_budget = sum((budgets[c] for c in categories if c in budgets), Decimal())
    lines.append(f"{'TOTAL':<{width}}  {total_spent:>10,.2f}  {total_budget:>10,.2f}")
    return "\n".join(lines)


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
