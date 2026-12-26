"""A summary table of who owes what."""
from typing import List, Tuple

from .errors import InvalidAmount, InvalidSplit
from .vendor.money import format_cents


def summary_table(rows: List[Tuple[str, int]]) -> str:
    """Return a plain-text table of names and amounts, with a total row."""
    if not rows:
        raise InvalidAmount("no rows to summarise")
    for name, cents in rows:
        if cents < 0:
            raise InvalidAmount(f"negative amount for {name}: {cents}")
    body = [(name, format_cents(cents)) for name, cents in rows]
    total = ("Total", format_cents(sum(c for _, c in rows)))
    left = max(len(r[0]) for r in body + [("Name", ""), total])
    right = max(len(r[1]) for r in body + [("", "Owes"), total])
    rule = "-" * left + "  " + "-" * right
    lines = ["Name".ljust(left) + "  " + "Owes".rjust(right), rule]
    lines += [n.ljust(left) + "  " + a.rjust(right) for n, a in body]
    lines += [rule, total[0].ljust(left) + "  " + total[1].rjust(right)]
    return "\n".join(lines)
