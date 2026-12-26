Entry ids.
- Every entry has a positive integer id, given in the order entries are created and stored in the data file. An id is
  never given to a second entry, also after a remove or an undo. Undoing a remove brings the entry back with its old id.
- Data files written by the earlier version (no ids) must still load; their entries get ids in the order stored.
- CLI: `list` prints one line per entry ordered by date, then id: `ID DATE AMOUNT NOTE` (amount as money, negative for
  withdrawals, no trailing space when the note is empty).
- CLI: `remove ID` removes that entry and prints `Removed ID`. Refuse an unknown id, or a removal that would leave the
  balance below zero at the end of any day. `remove` can be undone.
