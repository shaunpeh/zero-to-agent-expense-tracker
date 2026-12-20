# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=2,<3"]
# ///
"""A read-only MCP server over an expenses CSV file.

Run it with: uv run mcp_server.py data/sample.csv

The `mcp` dependency is declared above as inline script metadata, so uv installs it in an
isolated environment for this script only and the project itself keeps no runtime dependencies.
"""

import argparse
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from expenses import budgets, report, storage
from expenses.models import Expense

server = MCPServer("expenses")
csv_path: Path

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)


def load_filtered(month: str, category: str | None = None) -> list[Expense]:
    """Read the CSV afresh on every call, so the tools see expenses added since startup."""
    # report.filter_expenses skips the month filter when month is empty, which would turn these
    # monthly tools into all-time totals without saying so.
    if not month.strip():
        raise ToolError("month is required (use YYYY-MM)")
    try:
        return report.filter_expenses(storage.load(csv_path), month=month, category=category)
    except ValueError as exc:
        # The project's ValueErrors (bad month, bad CSV row) carry messages meant for the user;
        # ToolError passes them on to the client, where a plain exception would be hidden.
        raise ToolError(str(exc)) from exc


@server.tool(annotations=READ_ONLY)
def list_expenses(month: str, category: str) -> list[dict[str, str]]:
    """List the expenses in one category during one month.

    Args:
        month: the month, as YYYY-MM (for example 2026-11).
        category: the category, for example groceries (case doesn't matter).
    """
    return [
        {
            "date": e.date.isoformat(),
            "amount": f"{e.amount:.2f}",
            "category": e.category,
            "note": e.note,
        }
        for e in load_filtered(month, category)
    ]


@server.tool(annotations=READ_ONLY)
def totals_by_category(month: str) -> dict[str, str]:
    """Total spent per category during one month, biggest first.

    Args:
        month: the month, as YYYY-MM (for example 2026-11).
    """
    totals = report.totals_by_category(load_filtered(month))
    return {category: f"{total:.2f}" for category, total in totals.items()}


@server.tool(annotations=READ_ONLY)
def budget_status(month: str) -> dict[str, dict[str, str]]:
    """Spent, budget and left for each category that has a budget, in one month.

    Args:
        month: the month, as YYYY-MM (for example 2026-11).
    """
    totals = report.totals_by_category(load_filtered(month))
    try:
        monthly_budgets = budgets.load(budgets.path_for(csv_path))
    except ValueError as exc:
        # Same as load_filtered: a bad budgets row should reach the client as a ToolError.
        raise ToolError(str(exc)) from exc
    return {
        category: {
            "spent": f"{totals.get(category, 0):.2f}",
            "budget": f"{budget:.2f}",
            "left": f"{budget - totals.get(category, 0):.2f}",
        }
        for category, budget in monthly_budgets.items()
    }


def main() -> None:
    global csv_path
    parser = argparse.ArgumentParser(description="Read-only MCP server for an expenses CSV file.")
    parser.add_argument("csv", type=Path, help="the expenses CSV file to read")
    args = parser.parse_args()
    if not args.csv.is_file():
        sys.exit(f"error: no such file: {args.csv}")
    csv_path = args.csv.resolve()
    server.run()  # stdio transport


if __name__ == "__main__":
    main()
