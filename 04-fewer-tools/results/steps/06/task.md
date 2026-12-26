Create `condo/report.py` with `monthly(ledger, start, end) -> list[tuple[str, int]]`: one ("YYYY-MM", cents) pair for
every calendar month from start's month to end's month inclusive, zero months included. Only deposits dated within
start..end (inclusive) count. end before start gives [].
