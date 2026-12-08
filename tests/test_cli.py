import pytest

from expenses.cli import main


@pytest.fixture
def csv_file(tmp_path):
    return tmp_path / "expenses.csv"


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


def test_report_bad_month_is_an_error(csv_file, capsys):
    assert main(["--file", str(csv_file), "report", "--month", "Nov"]) == 1
    assert "YYYY-MM" in capsys.readouterr().err
