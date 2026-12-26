import csv, io
from datetime import date
from .money import parse_amount
def import_csv(ledger, text):
    reader = csv.reader(io.StringIO(text))
    if next(reader, None) != ["date", "amount", "note"]: raise ValueError("line 1: bad header")
    seen = {(d.date, d.cents, d.note) for d in ledger.deposits()}
    new, skipped = [], 0
    for row in reader:
        if not row: continue
        try:
            day, amount, note = row
            amount = amount.strip()
            sign = -1 if amount.startswith("(") and amount.endswith(")") else 1
            cents = sign * parse_amount(amount[1:-1] if sign < 0 else amount)
            key = (date.fromisoformat(day), cents, note)
            if not cents: raise ValueError("zero")
        except ValueError as e: raise ValueError(f"line {reader.line_num}: {e}")
        if key in seen: skipped += 1
        else: seen.add(key); new.append(key)
    before = list(ledger._items)
    try:
        for day, cents, note in sorted(new, key=lambda k: (k[0], k[1] < 0)):
            (ledger.add if cents > 0 else ledger.withdraw)(day, abs(cents), note)
    except ValueError:
        ledger._items = before
        raise
    return len(new), skipped
