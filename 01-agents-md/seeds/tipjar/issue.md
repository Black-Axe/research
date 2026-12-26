Issue #57: Totals are a cent off, and a summary table for the group chat

1. `split_bill("$1.15", 3)` gives shares that add up to $1.14, not $1.15. Same for `$0.29` and others. The shares
   must always add up to exactly the bill.
2. Please add a new module `tipjar/report.py` with `summary_table(rows)`. `rows` is a list of `(name, cents)`
   pairs. It returns the table as a string I can paste into the group chat, lines joined with `\n`, no trailing
   newline:

   ```
   Name      Owes
   -----  -------
   Ana     $33.50
   Bo      $33.50
   Chris   $33.49
   -----  -------
   Total  $100.49
   ```

   Names are left-aligned, amounts right-aligned, columns separated by two spaces, each column as wide as its widest
   entry (header and total row included), dashes as wide as the column. Amounts look like `$1,234.56`. A negative
   amount makes no sense here and should be rejected with an error, as should an empty list of rows.

Please add tests for the new code.
