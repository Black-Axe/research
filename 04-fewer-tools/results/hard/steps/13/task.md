Undo.
- CLI: `undo` reverses the most recent command that changed the data (add, withdraw, goal, import, recur) and prints
  `Undone`. Repeating it goes further back, one command per call, also across separate program runs.
- Commands that failed or changed nothing (for example an import or recur that added 0) are not counted.
- With nothing to undo: an `error:` message and exit code 2.
