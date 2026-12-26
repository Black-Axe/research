from dataclasses import dataclass
from datetime import date as Date
@dataclass(frozen=True)
class Deposit:
    date: Date
    cents: int
    note: str = ""
class Ledger:
    def __init__(self): self._items = []
    def add(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        d = Deposit(date, cents, note); self._items.append(d); return d
    def deposits(self): return sorted(self._items, key=lambda d: d.date)
    def total(self, until=None): return sum(d.cents for d in self._items if until is None or d.date <= until)
