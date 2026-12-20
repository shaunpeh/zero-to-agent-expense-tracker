from decimal import Decimal
from pathlib import Path

import pytest

from expenses import budgets

SAMPLE = Path(__file__).parent.parent / "data" / "sample-budgets.csv"


def test_path_for_sits_next_to_expenses_file():
    assert budgets.path_for(Path("data/sample.csv")) == Path("data/sample-budgets.csv")
    assert budgets.path_for(Path("expenses.csv")) == Path("expenses-budgets.csv")


def test_load_missing_file_returns_empty_dict(tmp_path):
    assert budgets.load(tmp_path / "nope.csv") == {}


def test_save_then_load_round_trips(tmp_path):
    path = tmp_path / "budgets.csv"
    data = {"groceries": Decimal("400.00"), "coffee": Decimal("30.00")}
    budgets.save(path, data)
    assert budgets.load(path) == data


def test_set_budget_adds_and_replaces(tmp_path):
    path = tmp_path / "budgets.csv"
    budgets.set_budget(path, "groceries", Decimal("400.00"))
    budgets.set_budget(path, "coffee", Decimal("30.00"))
    budgets.set_budget(path, "groceries", Decimal("350.00"))
    assert budgets.load(path) == {"groceries": Decimal("350.00"), "coffee": Decimal("30.00")}


def test_set_budget_normalises_category(tmp_path):
    path = tmp_path / "budgets.csv"
    budgets.set_budget(path, "  Groceries ", Decimal("400.00"))
    assert list(budgets.load(path)) == ["groceries"]


def test_load_rejects_bad_amount(tmp_path):
    path = tmp_path / "budgets.csv"
    path.write_text("category,amount\ngroceries,lots\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not a valid amount"):
        budgets.load(path)


def test_load_rejects_missing_column(tmp_path):
    path = tmp_path / "budgets.csv"
    path.write_text("category\ngroceries\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing column\(s\): amount"):
        budgets.load(path)


def test_load_rejects_short_row(tmp_path):
    path = tmp_path / "budgets.csv"
    path.write_text("category,amount\ngroceries\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"line 2: missing value\(s\) for amount"):
        budgets.load(path)


def test_sample_budgets_load():
    assert budgets.load(SAMPLE)["groceries"] == Decimal("150.00")
