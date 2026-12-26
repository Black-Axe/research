Create `condo/storage.py`.
- `save(path, ledger)` writes JSON (dates as YYYY-MM-DD). `path` may be a str or Path.
- `load(path) -> Ledger`. A missing file gives an empty ledger. A file that is not valid saved data (bad JSON, wrong
  shape, bad date or amount) raises ValueError.
