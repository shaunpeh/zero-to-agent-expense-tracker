from datetime import date
from decimal import Decimal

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


def test_totals_by_category_biggest_first():
    totals = report.totals_by_category(EXPENSES)
    assert totals == {"groceries": Decimal("100.25"), "coffee": Decimal("14.50")}
    assert list(totals) == ["groceries", "coffee"]


def test_totals_by_month_in_date_order():
    totals = report.totals_by_month(EXPENSES)
    assert totals == {"2026-10": Decimal("10.00"), "2026-11": Decimal("104.75")}


def test_format_table_includes_grand_total():
    table = report.format_table({"rent": Decimal("1450"), "coffee": Decimal("4.5")}, "Category")
    assert "rent" in table
    assert "1,450.00" in table
    assert table.splitlines()[-1].split() == ["TOTAL", "1,454.50"]


def test_format_table_empty():
    assert report.format_table({}, "Category") == "No expenses found."
