"""The Expense record and helpers for turning text into its fields."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Expense:
    date: date
    amount: Decimal
    category: str
    note: str = ""


def parse_amount(text: str) -> Decimal:
    """Turn '12.50' or '$12.50' into Decimal('12.50')."""
    cleaned = text.strip().removeprefix("$").replace(",", "")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"not a valid amount: {text!r}") from None
    # Decimal accepts 'NaN' and 'Infinity'; comparing or rounding them raises InvalidOperation.
    if not amount.is_finite():
        raise ValueError(f"not a valid amount: {text!r}")
    try:
        amount = amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        # Too many digits to round to cents within Decimal's default precision.
        raise ValueError(f"amount is too large: {text!r}") from None
    # Check after rounding, so that e.g. 0.001 (which rounds to 0.00) is rejected too.
    if amount <= 0:
        raise ValueError(f"amount must be positive: {text!r}")
    return amount


def parse_date(text: str) -> date:
    """Turn '2026-11-03' into a date."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValueError(f"not a valid date (use YYYY-MM-DD): {text!r}") from None


def normalise_category(text: str) -> str:
    """Categories are stored lower-case with no surrounding spaces."""
    category = text.strip().lower()
    if not category:
        raise ValueError("category cannot be empty")
    return category
