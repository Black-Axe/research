"""Best-before dates and what to use up first."""
import re
from datetime import date, datetime, timedelta
from typing import List

from .errors import InvalidDate
from .items import Item

_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y")
_SHAPES = (re.compile(r"^\d{4}-\d{2}-\d{2}$"), re.compile(r"^\d{2}/\d{2}/\d{4}$"),
           re.compile(r"^\d{1,2} [A-Za-z]{3} \d{4}$"))


def parse_date(text: str) -> date:
    """The date in text, written as 2026-03-04, 04/03/2026 or 4 Mar 2026."""
    cleaned = text.strip()
    for fmt, shape in zip(_FORMATS, _SHAPES):
        if shape.match(cleaned):
            try:
                return datetime.strptime(cleaned, fmt).date()
            except ValueError:
                break
    raise InvalidDate(f"not a best-before date: {text!r}")


def expiring(items: List[Item], today: date, days: int) -> List[Item]:
    """Items whose best-before date is between today and today + days (inclusive), soonest first."""
    last = today + timedelta(days=days)
    dated = [(parse_date(i.best_before), n, i) for n, i in enumerate(items) if i.best_before]
    return [i for d, _, i in sorted(dated, key=lambda t: (t[0], t[1])) if today <= d <= last]
