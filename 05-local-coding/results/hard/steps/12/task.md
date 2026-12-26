Withdrawals.
- `Ledger.withdraw(date, cents, note="")`: `cents` is a positive int. It is stored as an entry with negative cents and
  counts in `total`, the monthly report, status and saving/loading. Refuse (ValueError, ledger unchanged) if the balance
  at the end of that day or of any later day would go below zero. `add` still rejects zero and negative amounts.
- CLI: `withdraw DATE AMOUNT [--note TEXT]` prints `Withdrew $X on DATE`.
- CSV import: an amount in parentheses, such as `(50.00)`, is a withdrawal with the same rule. Import stays all or
  nothing, and rows are applied in date order (deposits before withdrawals on the same day).
- Loading a data file that has a zero amount, or a balance below zero at the end of any day, raises ValueError.
- The projected date is unknown when the recent monthly average is zero or negative.
