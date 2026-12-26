Machine-readable report.
- CLI: `report --json [--today DATE]` prints one JSON object and nothing else, with exactly these keys: `saved`,
  `target`, `diff`, `needed_per_month` (all whole cents), `state`, `projected` (ISO date string or null) and `entries`
  (how many entries are dated on or before today).
- All of these, and the normal `report`, must use only entries dated on or before today.
