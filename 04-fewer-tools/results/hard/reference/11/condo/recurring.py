import calendar
from datetime import date
def occurrences(first, until):
    out, y, m = [], first.year, first.month
    while True:
        d = date(y, m, min(first.day, calendar.monthrange(y, m)[1]))
        if d > until: return out
        out.append(d); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
def apply_rule(ledger, first, cents, until, note=""):
    if cents <= 0: raise ValueError("cents must be a positive int")
    seen = {(d.date, d.cents, d.note) for d in ledger.deposits()}
    new = [d for d in occurrences(first, until) if (d, cents, note) not in seen]
    for d in new: ledger.add(d, cents, note)
    return len(new)
