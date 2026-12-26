Create `condo/goal.py`.
- `Goal(target_cents, target_date, start_date, start_cents=0)`, immutable. ValueError if target_cents <= 0,
  start_cents < 0, or target_date is not after start_date.
- `months_left(goal, today) -> int`: whole calendar months from today to target_date (2026-01-15 to 2026-03-15 is 2,
  to 2026-03-14 is 1), never less than 1.
- `required_monthly(goal, today, saved_cents) -> int`: what must be saved each remaining month, rounded up to a cent;
  0 once saved_cents reaches the target.
