Monthly recurring deposits.
- `condo/recurring.py`: `occurrences(first, until) -> list[date]`: one date per month from `first` through `until`
  (inclusive), on the same day of month as `first`. In a shorter month use its last day, and go back to the original
  day afterwards (Jan 31, Feb 28, Mar 31).
- `apply_rule(ledger, first, cents, until, note="") -> int`: add one deposit per occurrence, skipping any that already
  exists with the same date, amount and note. Return how many were added.
- CLI: `recur FIRST AMOUNT --until DATE [--note TEXT]` prints `Added N`.
