Issue #88: Back-to-back shifts flagged as conflicts, and shift lengths as text

1. Ana works 9:00-13:00 and then 13:00-17:00. `conflicts()` reports that as a double booking. A shift that ends
   exactly when the next one starts is not a conflict; only real overlaps are.
2. People type shift lengths in the rota sheet in different ways. Please add a new module
   `shiftplan/durations.py` with `parse_duration(text)` that returns a `datetime.timedelta`. It should accept
   `1h30m`, `90m`, `2h`, `45s`, `1h 15m` (spaces allowed between parts), and the ISO 8601 form our HR system
   exports, like `PT1H30M` or `PT45M`. Units are `h`, `m`, `s` in that order, upper or lower case. Empty text,
   unknown units, units out of order, and a total of zero should be rejected with an error.

Please add tests for the new code.
