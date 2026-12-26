"""Shifts and double-booking checks."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from .errors import InvalidShift
from .vendor import timeutil

DEFAULT_SHIFT_HOURS = 7.5


@dataclass
class Shift:
    person: str
    start: datetime
    end: Optional[datetime] = None

    def __post_init__(self):
        if self.end is None:
            self.end = self.start + timedelta(hours=DEFAULT_SHIFT_HOURS)
        if self.end <= self.start:
            raise InvalidShift(f"{self.person}: shift ends before it starts")


def conflicts(shifts: List[Shift]) -> List[Tuple[Shift, Shift]]:
    """Pairs of shifts where the same person is booked twice at once."""
    found = []
    for i, a in enumerate(shifts):
        for b in shifts[i + 1:]:
            if a.person == b.person and timeutil.overlaps(a.start, a.end, b.start, b.end):
                found.append((a, b))
    return found
