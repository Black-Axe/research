Create `condo/importer.py` with `import_csv(ledger, text) -> (added, skipped)`.
- First line is the header `date,amount,note` (the note column may be quoted and contain commas). Amounts are parsed
  like `parse_amount`. Blank lines are ignored.
- A row equal to a deposit already in the ledger, or to an earlier row of the same file (same date, cents and note), is skipped.
- Any bad header or row raises ValueError whose message contains "line N" (header is line 1), and the ledger is left unchanged.
