import pytest

from expenses import __version__, storage
from expenses.cli import main


@pytest.fixture
def csv_file(tmp_path):
    return tmp_path / "expenses.csv"


def test_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"expenses {__version__}"


def test_add_then_list(csv_file, capsys):
    assert main(["--file", str(csv_file), "add", "4.50", "Coffee", "--date", "2026-11-02"]) == 0
    assert "Added 4.50 to coffee on 2026-11-02." in capsys.readouterr().out

    assert main(["--file", str(csv_file), "list"]) == 0
    out = capsys.readouterr().out
    assert "2026-11-02" in out
    assert "coffee" in out


def test_add_rejects_bad_amount(csv_file, capsys):
    assert main(["--file", str(csv_file), "add", "lots", "coffee"]) == 1
    assert "not a valid amount" in capsys.readouterr().err
    assert not csv_file.exists()


def test_add_rejects_nan_amount(csv_file, capsys):
    assert main(["--file", str(csv_file), "add", "NaN", "food"]) == 1
    assert "not a valid amount" in capsys.readouterr().err
    assert not csv_file.exists()


def test_list_empty(csv_file, capsys):
    main(["--file", str(csv_file), "list"])
    assert capsys.readouterr().out.strip() == "No expenses found."


def test_report_by_category(csv_file, capsys):
    main(["--file", str(csv_file), "add", "80", "groceries", "--date", "2026-11-02"])
    main(["--file", str(csv_file), "add", "4.50", "coffee", "--date", "2026-11-03"])
    capsys.readouterr()

    main(["--file", str(csv_file), "report"])
    out = capsys.readouterr().out
    assert out.index("groceries") < out.index("coffee")
    assert "84.50" in out


def test_report_by_month(csv_file, capsys):
    main(["--file", str(csv_file), "add", "10", "coffee", "--date", "2026-10-30"])
    main(["--file", str(csv_file), "add", "20", "coffee", "--date", "2026-11-01"])
    capsys.readouterr()

    main(["--file", str(csv_file), "report", "--by", "month"])
    out = capsys.readouterr().out
    assert "2026-10" in out and "2026-11" in out


def test_list_filtered_by_month(csv_file, capsys):
    main(["--file", str(csv_file), "add", "10", "coffee", "--date", "2026-10-30"])
    main(["--file", str(csv_file), "add", "20", "coffee", "--date", "2026-11-01"])
    capsys.readouterr()

    main(["--file", str(csv_file), "list", "--month", "2026-10"])
    out = capsys.readouterr().out
    assert "2026-10-30" in out
    assert "2026-11-01" not in out


def test_budget_set_then_list(csv_file, capsys):
    assert main(["--file", str(csv_file), "budget", "set", "Groceries", "400"]) == 0
    assert "Budget for groceries set to 400.00 a month." in capsys.readouterr().out
    assert (csv_file.parent / "expenses-budgets.csv").exists()

    assert main(["--file", str(csv_file), "budget", "list"]) == 0
    out = capsys.readouterr().out
    assert "groceries" in out and "400.00" in out


def test_budget_list_empty(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "list"])
    assert capsys.readouterr().out.strip() == "No budgets set."


def test_budget_set_rejects_bad_amount(csv_file, capsys):
    assert main(["--file", str(csv_file), "budget", "set", "groceries", "0"]) == 1
    assert "amount must be positive" in capsys.readouterr().err


def test_add_under_budget_does_not_warn(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "100"])
    assert main(["--file", str(csv_file), "add", "60", "groceries", "--date", "2026-11-02"]) == 0
    assert main(["--file", str(csv_file), "add", "40", "groceries", "--date", "2026-11-03"]) == 0
    assert capsys.readouterr().err == ""


def test_add_over_budget_warns_and_still_saves(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "100"])
    main(["--file", str(csv_file), "add", "60", "groceries", "--date", "2026-11-02"])
    capsys.readouterr()

    assert main(["--file", str(csv_file), "add", "50", "groceries", "--date", "2026-11-03"]) == 0
    captured = capsys.readouterr()
    assert "Added 50.00 to groceries" in captured.out
    assert captured.err.strip() == (
        "warning: groceries is 10.00 over its 100.00 budget for 2026-11 (spent 110.00)."
    )
    assert len(storage.load(csv_file)) == 2


def test_add_checks_the_expenses_own_month(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "100"])
    main(["--file", str(csv_file), "add", "90", "groceries", "--date", "2026-10-15"])
    main(["--file", str(csv_file), "add", "90", "groceries", "--date", "2026-11-15"])
    assert capsys.readouterr().err == ""


def test_add_over_budget_in_december(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "coffee", "10"])
    main(["--file", str(csv_file), "add", "6", "coffee", "--date", "2026-12-20"])
    main(["--file", str(csv_file), "add", "6", "coffee", "--date", "2026-12-21"])
    assert "2.00 over its 10.00 budget for 2026-12" in capsys.readouterr().err


def test_add_without_budget_does_not_warn(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "1"])
    main(["--file", str(csv_file), "add", "500", "rent", "--date", "2026-11-01"])
    assert capsys.readouterr().err == ""


def test_monthly_report_shows_budgets(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "100"])
    main(["--file", str(csv_file), "add", "120", "groceries", "--date", "2026-11-02"])
    main(["--file", str(csv_file), "add", "80", "groceries", "--date", "2026-12-02"])
    capsys.readouterr()

    main(["--file", str(csv_file), "report", "--month", "2026-11"])
    out = capsys.readouterr().out
    assert "Budget" in out
    groceries = next(line for line in out.splitlines() if line.startswith("groceries"))
    assert groceries.split() == ["groceries", "120.00", "100.00", "-20.00", "OVER"]


def test_report_without_month_has_no_budget_column(csv_file, capsys):
    main(["--file", str(csv_file), "budget", "set", "groceries", "100"])
    main(["--file", str(csv_file), "add", "120", "groceries", "--date", "2026-11-02"])
    capsys.readouterr()

    main(["--file", str(csv_file), "report"])
    assert "Budget" not in capsys.readouterr().out


def test_monthly_report_without_budgets_is_unchanged(csv_file, capsys):
    main(["--file", str(csv_file), "add", "120", "groceries", "--date", "2026-11-02"])
    capsys.readouterr()

    main(["--file", str(csv_file), "report", "--month", "2026-11"])
    assert "Budget" not in capsys.readouterr().out


def test_report_bad_month_is_an_error(csv_file, capsys):
    assert main(["--file", str(csv_file), "report", "--month", "Nov"]) == 1
    assert "YYYY-MM" in capsys.readouterr().err


def test_short_row_in_expenses_is_an_error_not_a_traceback(csv_file, capsys):
    csv_file.write_text("date,amount,category,note\n2026-11-01,5.00\n", encoding="utf-8")
    assert main(["--file", str(csv_file), "list"]) == 1
    assert "line 2: missing value(s) for category" in capsys.readouterr().err


def test_missing_column_in_budgets_is_an_error_not_a_traceback(csv_file, capsys):
    csv_file.with_name("expenses-budgets.csv").write_text("category\ncoffee\n", encoding="utf-8")
    assert main(["--file", str(csv_file), "budget", "list"]) == 1
    assert "missing column(s): amount" in capsys.readouterr().err


STATEMENT = "data/sample-statement.csv"


def import_args(csv_file, *extra):
    return ["--file", str(csv_file), "import", STATEMENT, "--bank", "simple", *extra]


def test_import_adds_debits(csv_file, capsys):
    assert main(import_args(csv_file)) == 0
    assert "Imported 6 expense(s), skipped 0 already present." in capsys.readouterr().out
    assert len(storage.load(csv_file)) == 6


def test_import_twice_skips_everything(csv_file, capsys):
    main(import_args(csv_file))
    capsys.readouterr()
    assert main(import_args(csv_file)) == 0
    assert "Imported 0 expense(s), skipped 6 already present." in capsys.readouterr().out
    assert len(storage.load(csv_file)) == 6


def test_import_skips_expenses_typed_in_by_hand(csv_file, capsys):
    main(["--file", str(csv_file), "add", "88.15", "groceries", "--date", "2026-12-02",
          "--note", "Weekly shop"])  # fmt: skip
    capsys.readouterr()
    assert main(import_args(csv_file)) == 0
    assert "Imported 5 expense(s), skipped 1 already present." in capsys.readouterr().out
    notes = [e.note for e in storage.load(csv_file)]
    assert "Weekly shop" in notes
    assert "WOOLWORTHS 1234 SYDNEY" not in notes


def test_import_dry_run_writes_nothing(csv_file, capsys):
    assert main(import_args(csv_file, "--dry-run")) == 0
    out = capsys.readouterr().out
    assert "Would import 6 expense(s), skipped 0 already present." in out
    assert "uncategorised" in out
    assert not csv_file.exists()


def test_import_needs_a_bank(csv_file):
    with pytest.raises(SystemExit) as exit_info:
        main(["--file", str(csv_file), "import", STATEMENT])
    assert exit_info.value.code == 2


def test_import_missing_statement_is_an_error(csv_file, capsys):
    assert main(["--file", str(csv_file), "import", "nope.csv", "--bank", "simple"]) == 1
    assert "nope.csv" in capsys.readouterr().err
