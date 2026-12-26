# Ledger: fix money handling, add bill splitting

`money.py` reads a household ledger: a CSV file with the header `date,category,amount`.

## Bugs
1. Totals come out like `0.30000000000000004`. Amounts are money: `parse_amount`, `totals` and `split`
   must return `decimal.Decimal` values with exactly two decimal places (`Decimal("3.00")`, not `Decimal("3")`).
2. `parse_amount` crashes on real bank exports. Accept an optional `$`, thousands commas (`$1,234.50`),
   spaces around the amount, a leading minus (`-3`), and parentheses for negatives (`(12.00)` is -12.00).
   Anything else (for example `""`, `abc`, `1.2.3`, `$`) raises `ValueError`. Amounts with more than two
   decimals are rounded to the nearest cent; exact halves round away from zero (`0.125` is `0.13`,
   `-0.125` is `-0.13`).
3. `totals` must skip rows whose category is blank and treat categories case-insensitively, reporting them
   in lower case. A row with a bad amount raises `ValueError` naming its line number in the file
   (the header is line 1).

## New: `split(amount, n)`
Split a bill between `n` people. Returns a list of `n` amounts in whole cents that add up exactly to
`amount` and differ from each other by at most one cent. Negative amounts (refunds) work the same way.
Shares that get an extra cent come first: `split(Decimal("10.00"), 3)` is `[3.34, 3.33, 3.33]` and
`split(Decimal("-10.00"), 3)` is `[-3.34, -3.33, -3.33]`. `n` below 1 raises `ValueError`.

## Rules
Standard library only. Don't change existing function signatures. Keep the existing test passing and add tests
for what you change. Run them with `python3 -m unittest discover tests`. Don't commit. Finish with a summary of at most 5 lines.
