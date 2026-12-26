from dataclasses import dataclass
from datetime import date
@dataclass(frozen=True)
class Goal:
    target_cents: int
    target_date: date
    start_date: date
    start_cents: int = 0
    def __post_init__(self):
        if self.target_cents <= 0 or self.start_cents < 0 or self.target_date <= self.start_date: raise ValueError("bad goal")
def months_left(goal, today):
    t = goal.target_date
    return max(1, (t.year - today.year) * 12 + t.month - today.month - (t.day < today.day))
def required_monthly(goal, today, saved_cents):
    return max(0, -(-(goal.target_cents - saved_cents) // months_left(goal, today)))
