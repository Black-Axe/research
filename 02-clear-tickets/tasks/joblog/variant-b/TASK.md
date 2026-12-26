# Job log: fix two bugs, add limits

`joblog.py` records jobs run by AI workers. Events look like
`{"id": "a1", "type": "fix", "status": "started", "at": "2026-12-16T15:00:00+00:00"}`.
Status is `started`, `done` or `failed`. `at` always has a UTC offset, but not always the same one.
A job has one `started` event and at most one `done` or `failed` event with the same id.

## Bugs
1. `jobs_on` puts evening jobs on the wrong day. A "day" means a calendar day in America/New_York.
   Return ids ordered by absolute start time (log lines can be out of order); break ties by file order.
2. If the Mac loses power mid-write, the last line of the log can be cut off and then everything crashes.
   Ignore a broken last line. A broken line anywhere else is real damage: raise `ValueError` naming the
   line number (counting from 1). Skip blank lines. A missing log file means no events yet.
   After a cut-off last line, the next `append_event` must not glue its event onto the broken text,
   and the log must still load afterwards.

## New: `can_start(path, job_type, now, caps, max_minutes=30)`
Returns `(allowed, reason)`. `now` is a timezone-aware datetime. `caps` maps job type to the number allowed per day.
Check in this order, with exactly these reasons:
- type not in `caps`: `(False, "unknown job type: <type>")`
- another job is still running: `(False, "busy: <id>")`. One job at a time across all types. A job that
  started `max_minutes` ago or longer and never finished is dead and does not block. If several are running, name
  the one that started first.
- cap reached: `(False, "daily cap reached: <type> <used>/<cap>")`. Every job started that New York day counts,
  including failed and dead ones.
- otherwise `(True, "ok")`

## Rules
Standard library only. Don't change existing function signatures. Keep the existing test passing and add tests
for what you change. Run them with `python3 -m unittest discover tests`. Don't commit. Finish with a summary of at most 5 lines.
