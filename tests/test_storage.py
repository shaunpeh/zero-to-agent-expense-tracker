from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from expenses import storage
from expenses.models import Expense

SAMPLE = Path(__file__).parent.parent / "data" / "sample.csv"


def test_load_missing_file_returns_empty_list(tmp_path):
    assert storage.load(tmp_path / "nope.csv") == []


def test_save_then_load_round_trips(tmp_path):
    path = tmp_path / "expenses.csv"
    expenses = [
        Expense(date(2026, 11, 2), Decimal("4.50"), "coffee", "Flat white"),
        Expense(date(2026, 11, 1), Decimal("82.10"), "groceries"),
    ]
    storage.save(path, expenses)
    loaded = storage.load(path)
    assert loaded == sorted(expenses, key=lambda e: e.date)


def test_note_with_comma_survives(tmp_path):
    path = tmp_path / "expenses.csv"
    expense = Expense(date(2026, 11, 2), Decimal("30.00"), "gifts", "Card, flowers")
    storage.save(path, [expense])
    assert storage.load(path) == [expense]


def test_add_appends_to_existing_file(tmp_path):
    path = tmp_path / "expenses.csv"
    storage.add(path, Expense(date(2026, 11, 1), Decimal("1.00"), "misc"))
    storage.add(path, Expense(date(2026, 11, 2), Decimal("2.00"), "misc"))
    assert [e.amount for e in storage.load(path)] == [Decimal("1.00"), Decimal("2.00")]


def test_load_rejects_missing_column(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("date,amount,note\n2026-11-01,5.00,x\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing column\(s\): category"):
        storage.load(path)


def test_load_rejects_short_row(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text(
        "date,amount,category,note\n2026-11-01,5.00,coffee,x\n2026-11-02,3.00\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match=r"line 3: missing value\(s\) for category"):
        storage.load(path)


def test_load_allows_row_without_note(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("date,amount,category,note\n2026-11-01,5.00,coffee\n", encoding="utf-8")
    assert storage.load(path)[0].note == ""


def test_load_empty_file_returns_empty_list(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("", encoding="utf-8")
    assert storage.load(path) == []


def test_sample_data_loads():
    expenses = storage.load(SAMPLE)
    assert len(expenses) >= 20
    assert all(e.amount > 0 for e in expenses)
