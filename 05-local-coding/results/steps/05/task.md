Create `condo/pace.py` with `status(goal, ledger, today) -> dict`:
- `saved`: goal.start_cents plus deposits dated on or before today.
- `expected`: a straight line by days from start_cents on start_date to target_cents on target_date, rounded down;
  held at start_cents before the start and target_cents after the end.
- `diff`: saved - expected.
- `state`: "on pace" if diff is within 1% of target_cents either way (inclusive), else "ahead" or "behind".
