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
            key = (date.fromisoformat(day), parse_amount(amount), note)
            if key[1] <= 0: raise ValueError("zero")
        except ValueError as e: raise ValueError(f"line {reader.line_num}: {e}")
        if key in seen: skipped += 1
        else: seen.add(key); new.append(key)
    for key in new: ledger.add(*key)
    return len(new), skipped
