"""Splitting a bill."""
from typing import List

from .errors import InvalidSplit
from .vendor import money


def split_cents(total: int, people: int) -> List[int]:
    """Split total cents between people; the first people get the extra cents."""
    if people < 1:
        raise InvalidSplit("need at least one person")
    share, extra = divmod(total, people)
    return [share + 1 if i < extra else share for i in range(people)]


def split_bill(amount: str, people: int) -> List[int]:
    """Split a bill written like '$90.00' or '90' between people. Returns cents."""
    return split_cents(money.to_cents(amount), people)
