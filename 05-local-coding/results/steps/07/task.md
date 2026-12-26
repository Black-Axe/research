Create `condo/forecast.py` with `projected_date(goal, ledger, today)`:
- If saved (start_cents plus deposits up to today) already reaches the target: return today.
- Otherwise take the average, rounded down, of the deposit totals of the three full calendar months before today's
  month (a month with no deposits counts as zero). If the average is 0 return None.
- Return the first day of the month that is n months after today's month, n = remaining / average rounded up.
