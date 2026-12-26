from dataclasses import dataclass, field
from datetime import date as Date
@dataclass(frozen=True)
class Deposit:
    date: Date
    cents: int
    note: str = ""
    id: int = field(default=0, compare=False)
class Ledger:
    def __init__(self): self._items, self.next_id = [], 1
    def _put(self, date, cents, note, id=None):
        d = Deposit(date, cents, note, id or self.next_id)
        self.next_id = max(self.next_id, d.id + 1); self._items.append(d); return d
    def add(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        return self._put(date, cents, note)
    def withdraw(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        days = {date} | {d.date for d in self._items if d.date >= date}
        if any(self.total(day) < cents for day in days): raise ValueError("balance would go below zero")
        return self._put(date, -cents, note)
    def restore(self, date, cents, note="", id=None): self._put(date, cents, note, id)
    def remove(self, id):
        gone = [d for d in self._items if d.id == id]
        if not gone: raise ValueError("no such id")
        kept = [d for d in self._items if d.id != id]
        if any(sum(d.cents for d in kept if d.date <= day) < 0 for day in {d.date for d in kept}): raise ValueError("balance would go below zero")
        self._items = kept
    def deposits(self): return sorted(self._items, key=lambda d: (d.date, d.id))
    def total(self, until=None): return sum(d.cents for d in self._items if until is None or d.date <= until)
