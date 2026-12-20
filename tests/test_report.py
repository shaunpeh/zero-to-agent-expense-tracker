from datetime import date
from decimal import Decimal

import pytest

from expenses import report
from expenses.models import Expense

EXPENSES = [
    Expense(date(2026, 10, 30), Decimal("10.00"), "coffee"),
    Expense(date(2026, 11, 2), Decimal("80.00"), "groceries"),
    Expense(date(2026, 11, 9), Decimal("4.50"), "coffee"),
    Expense(date(2026, 11, 30), Decimal("20.25"), "groceries"),
]


def test_month_key_pads_month():
    assert report.month_key(date(2026, 3, 9)) == "2026-03"


def test_month_range():
    assert report.month_range("2026-11") == (date(2026, 11, 1), date(2026, 12, 1))


def test_month_range_december_rolls_over_to_next_year():
    assert report.month_range("2026-12") == (date(2026, 12, 1), date(2027, 1, 1))


def test_month_range_rejects_bad_month():
    with pytest.raises(ValueError, match="YYYY-MM"):
        report.month_range("November")


def test_filter_by_month():
    november = report.filter_expenses(EXPENSES, month="2026-11")
    assert [e.date.day for e in november] == [2, 9, 30]


def test_filter_by_category_ignores_case():
    coffee = report.filter_expenses(EXPENSES, category="Coffee")
    assert [e.amount for e in coffee] == [Decimal("10.00"), Decimal("4.50")]


def test_filter_by_month_and_category():
    result = report.filter_expenses(EXPENSES, month="2026-11", category="coffee")
    assert [e.amount for e in result] == [Decimal("4.50")]


def test_totals_by_category_biggest_first():
    totals = report.totals_by_category(EXPENSES)
    assert totals == {"groceries": Decimal("100.25"), "coffee": Decimal("14.50")}
    assert list(totals) == ["groceries", "coffee"]


def test_totals_by_month_in_date_order():
    totals = report.totals_by_month(EXPENSES)
    assert totals == {"2026-10": Decimal("10.00"), "2026-11": Decimal("104.75")}


def test_month_spent():
    assert report.month_spent(EXPENSES, "2026-11", "groceries") == Decimal("100.25")
    assert report.month_spent(EXPENSES, "2026-10", "groceries") == Decimal("0")


def test_month_spent_in_december():
    december = [
        Expense(date(2026, 12, 31), Decimal("5.00"), "coffee"),
        Expense(date(2027, 1, 1), Decimal("7.00"), "coffee"),
    ]
    assert report.month_spent(december, "2026-12", "coffee") == Decimal("5.00")


def test_format_budget_table_rows():
    totals = {"groceries": Decimal("412.50"), "rent": Decimal("1450"), "coffee": Decimal("4.50")}
    budgets = {"groceries": Decimal("400"), "coffee": Decimal("30"), "transport": Decimal("60")}
    table = report.format_budget_table(totals, budgets)
    rows = {line.split()[0]: line.split()[1:] for line in table.splitlines()}
    assert rows["groceries"] == ["412.50", "400.00", "-12.50", "OVER"]
    assert rows["coffee"] == ["4.50", "30.00", "25.50"]
    assert rows["rent"] == ["1,450.00", "-", "-"]
    assert rows["transport"] == ["0.00", "60.00", "60.00"]
    # TOTAL only counts budgeted categories (groceries, coffee, transport), not rent.
    assert rows["TOTAL"] == ["417.00", "490.00", "73.00"]
    assert table.splitlines()[-1].split() == ["ALL", "SPENDING", "1,867.00"]


def test_format_budget_table_total_over_budget():
    table = report.format_budget_table(
        {"groceries": Decimal("120"), "rent": Decimal("1450")}, {"groceries": Decimal("100")}
    )
    total = next(line for line in table.splitlines() if line.startswith("TOTAL"))
    assert total.split() == ["TOTAL", "120.00", "100.00", "-20.00", "OVER"]


def test_format_budget_table_order_spent_then_unspent_budgets():
    table = report.format_budget_table(
        {"rent": Decimal("1450"), "coffee": Decimal("4.5")}, {"transport": Decimal("60")}
    )
    labels = [line.split()[0] for line in table.splitlines()[2:-3]]
    assert labels == ["rent", "coffee", "transport"]


def test_format_budget_table_empty():
    assert report.format_budget_table({}, {}) == "No expenses found."


def test_format_table_includes_grand_total():
    table = report.format_table({"rent": Decimal("1450"), "coffee": Decimal("4.5")}, "Category")
    assert "rent" in table
    assert "1,450.00" in table
    assert table.splitlines()[-1].split() == ["TOTAL", "1,454.50"]


def test_format_table_empty():
    assert report.format_table({}, "Category") == "No expenses found."
