"""Splitting a bill."""
from decimal import Decimal, InvalidOperation
from typing import List

from .errors import InvalidAmount, InvalidSplit


def split_cents(total: int, people: int) -> List[int]:
    """Split total cents between people; the first people get the extra cents."""
    if people < 1:
        raise InvalidSplit("need at least one person")
    share, extra = divmod(total, people)
    return [share + 1 if i < extra else share for i in range(people)]


def split_bill(amount: str, people: int) -> List[int]:
    """Split a bill written like '$90.00' or '90' between people. Returns cents."""
    return split_cents(to_cents(amount), people)


def to_cents(amount: str) -> int:
    """Whole cents in an amount written like '$1,234.56', without float rounding."""
    try:
        value = Decimal(amount.strip().replace("$", "").replace(",", ""))
    except InvalidOperation:
        raise InvalidAmount(f"not an amount: {amount!r}") from None
    return int(value * 100)
