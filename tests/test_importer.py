from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from expenses.importer import BANKS, categorise, new_only, parse_simple
from expenses.models import Expense

SAMPLE = Path("data/sample-statement.csv")
HEADER = "Transaction Date,Description,Debit,Credit,Balance\n"


def write(tmp_path, body):
    path = tmp_path / "statement.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_simple_bank_is_registered():
    assert BANKS["simple"] is parse_simple


def test_parse_sample_keeps_debits_only():
    expenses = parse_simple(SAMPLE)
    assert len(expenses) == 6
    notes = [e.note for e in expenses]
    assert "SALARY ACME PTY LTD" not in notes
    assert "REFUND WOOLWORTHS" not in notes


def test_parse_sample_dates_amounts_and_notes():
    rent = parse_simple(SAMPLE)[0]
    assert rent == Expense(date(2026, 12, 1), Decimal("1450.00"), "rent", "RENT PAYMENT REF 1182")


def test_parse_sample_categories():
    categories = {e.note: e.category for e in parse_simple(SAMPLE)}
    assert categories["WOOLWORTHS 1234 SYDNEY"] == "groceries"
    assert categories["COLES 0457 NEWTOWN"] == "groceries"
    assert categories["THE COFFEE CLUB"] == "coffee"
    assert categories["OPAL TRAVEL SYDNEY"] == "transport"
    assert categories["BUNNINGS WAREHOUSE, ALEXANDRIA"] == "uncategorised"


def test_categorise_ignores_case():
    assert categorise("woolworths metro") == "groceries"


def test_categorise_falls_back_to_uncategorised():
    assert categorise("SOMETHING ELSE") == "uncategorised"


@pytest.mark.parametrize("description", ["CURRENT ACCOUNT FEE", "NICOLES CAFE", "OPALINE"])
def test_categorise_matches_whole_words_only(description):
    assert categorise(description) == "uncategorised"


def test_zero_debit_is_skipped_like_a_blank_one(tmp_path):
    path = write(tmp_path, "03/12/2026,SALARY,0.00,3200.00,0\n04/12/2026,OPAL,12.40,0.00,0\n")
    assert [e.note for e in parse_simple(path)] == ["OPAL"]


def test_negative_debit_is_an_error(tmp_path):
    path = write(tmp_path, "04/12/2026,OPAL,-12.40,,0\n")
    with pytest.raises(ValueError, match=r"line 2: amount must be positive"):
        parse_simple(path)


def test_byte_order_mark_is_ignored(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_text(HEADER + "04/12/2026,OPAL,12.40,,0\n", encoding="utf-8-sig")
    assert [e.note for e in parse_simple(path)] == ["OPAL"]


def test_bad_date_names_the_line(tmp_path):
    path = write(tmp_path, "2026-12-01,SHOP,10.00,,0\n")
    with pytest.raises(ValueError, match=r"line 2: not a valid date"):
        parse_simple(path)


def test_bad_amount_names_the_line(tmp_path):
    path = write(tmp_path, "01/12/2026,SHOP,1.00,,0\n02/12/2026,SHOP,lots,,0\n")
    with pytest.raises(ValueError, match=r"line 3: not a valid amount"):
        parse_simple(path)


def test_missing_column_is_reported(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_text("Date,Description,Debit\n01/12/2026,SHOP,1.00\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing column\(s\): Transaction Date"):
        parse_simple(path)


def expense(day, amount, note="", category="groceries"):
    return Expense(date(2026, 12, day), Decimal(amount), category, note)


def test_new_only_matches_on_date_and_amount_only():
    existing = [expense(2, "88.15", "Weekly shop")]
    incoming = [expense(2, "88.15", "WOOLWORTHS 1234"), expense(3, "88.15", "WOOLWORTHS 1234")]
    assert new_only(existing, incoming) == [incoming[1]]


def test_new_only_counts_repeated_expenses():
    existing = [expense(9, "4.80", category="coffee")]
    incoming = [expense(9, "4.80", "COFFEE"), expense(9, "4.80", "COFFEE")]
    assert new_only(existing, incoming) == [incoming[1]]
