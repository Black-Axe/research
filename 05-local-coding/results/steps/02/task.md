Create `condo/ledger.py`.
- `Deposit`: immutable record with `date`, `cents`, `note` (default "").
- `Ledger()`: `add(date, cents, note="")` returns the Deposit; cents must be a positive int (not bool), else ValueError.
  `deposits()` returns a new list sorted by date (same date keeps the order added). `total(until=None)` sums cents,
  counting only deposits dated on or before `until` when given.
