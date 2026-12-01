from datetime import date
from decimal import Decimal

import pytest

from expenses.models import Expense, normalise_category, parse_amount, parse_date


def test_parse_amount_plain():
    assert parse_amount("12.5") == Decimal("12.50")


def test_parse_amount_strips_dollar_sign_and_commas():
    assert parse_amount(" $1,250.00 ") == Decimal("1250.00")


@pytest.mark.parametrize("text", ["abc", "", "0", "-4.20"])
def test_parse_amount_rejects_bad_input(text):
    with pytest.raises(ValueError):
        parse_amount(text)


def test_parse_date():
    assert parse_date("2026-11-03") == date(2026, 11, 3)


def test_parse_date_rejects_other_formats():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        parse_date("03/11/2026")


def test_normalise_category():
    assert normalise_category("  Groceries ") == "groceries"


def test_normalise_category_rejects_blank():
    with pytest.raises(ValueError):
        normalise_category("   ")


def test_expense_note_defaults_to_empty():
    expense = Expense(date(2026, 11, 3), Decimal("4.20"), "coffee")
    assert expense.note == ""
