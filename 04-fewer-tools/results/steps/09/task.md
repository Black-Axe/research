Add a command line: `python -m condo --data FILE <command>`.
- `add DATE AMOUNT [--note TEXT]` prints `Added $X on DATE`.
- `goal TARGET DATE --start-date DATE [--start AMOUNT]` saves the goal in the same data file and prints `Goal $X by DATE`.
- `status [--today DATE]` prints `Saved $X of $T (STATE)`; without a goal it is an error.
Errors (bad amount, date, data file, or no goal) print one line starting `error:` to stderr and exit with code 2.
In `condo/storage.py`, `save(path, ledger)` must keep any saved goal; add `save_goal(path, goal)` and
`load_goal(path) -> Goal or None`. `save_goal` must keep the deposits.
