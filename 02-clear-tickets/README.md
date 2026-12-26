<!-- study: 02 | date: 2026-12-18 -->
![Black Axe Research 02](letterhead.png)

# Does a clearer ticket turn "done" into "done right"?

## TL;DR

- **"Done" was not proof.** A coding agent said "done" in 40 of 40 runs, and its own tests passed in all 40, yet only
  34 passed every check of a hidden grader it never saw.
- **The misses sat where the ticket was vague.** All 6 failures were on the one rule each ticket left vague: 6 of 20 runs with the
  original ticket, 0 of 20 with a clarified one.
- **One sentence made most of the difference.** In one task it took the agent from 0 of 5 runs to 5 of 5.
- **This is a demonstration, not a benchmark:** one agent setup and three small tasks.

![Runs that passed every hidden check, original vs clarified ticket, by task](chart.svg)

## What it means for you

- **If you use AI for everyday work:** say exactly what a right result looks like, and check the result yourself. "Done"
  only tells you the AI has stopped.
- **If you're a developer:** spell out the easy-to-miss rules in the ticket, such as rounding, ties and ordering. Add
  your own check for the ones that matter, because the agent's tests can pass while the answer is wrong.
- **If you're a small team:** have someone read each ticket for vague rules before an agent starts, and keep a check
  the agent didn't write. That is our reading of three small tasks, so try it on your own work first.

## What we tested

**One agent setup:** the `builder` profile of [Hermes](https://github.com/NousResearch/hermes-agent) v1.0.6, with
`gpt-6.1-terra` at medium reasoning effort, in a Docker container with no network that could see only its own run
folder.

**Three small Python tasks**, each with seed code, one seed test and a ticket (`TASK.md`):

| task | what the agent must do | hidden checks | the vague rule |
|---|---|---|---|
| job log | fix a time-zone bug and crash-safe reading, add a concurrency and daily-cap gate | 18 | ids come back by absolute start time, ties in file order |
| bill splitting | money as `Decimal` cents, real bank formats, per-category totals, bill splitting | 20 | halves round away from zero; shares with the extra cent come first |
| notification preview | whitespace, cutting at word boundaries with `…`, `@mention` detection | 17 | the `…` counts toward the length limit |

**Two tickets per task, same seed code.** The original ticket (A) is the task as a person would first write it,
with one or two requirements left open. The clarified ticket (B) is the same text with those requirements spelled
out, in one added sentence or a sentence and a clause. Only `TASK.md` differs:
`diff -r tasks/preview/variant-a tasks/preview/variant-b`.

**Two scores that never mix:** the agent's own test suite, which it could see and run, and the hidden checks, which
it never saw. Hidden checks that depend on how the vague rule is read are the **clarified checks**; the rest are
**core checks**, specified the same way in both tickets.

**Graders checked against two readings.** For each task, a reference solution must pass every hidden check, and a
solution following a different but fair reading of the original ticket must fail exactly the clarified checks. So
core checks don't depend on the vague rule and clarified checks do (`selfcheck.py`).

**Runs.** 40 runs on 2026-12-17 and 18: 10 per ticket for the job log, 5 per ticket for the other two, each on a
fresh copy of the seed, A and B interleaved within each task.

**Deviations from the frozen method:** the method was not frozen before the runs, and the hidden checks were
tightened after them; every run was re-scored and no run's result changed. Listed in `study.json`.

## Results

| task | ticket | said done | own tests passed | every hidden check | core checks | clarified checks |
|---|---|---|---|---|---|---|
| job log | original | 10/10 | 10/10 | 9/10 | 10/10 | 9/10 |
| job log | clarified | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| bill splitting | original | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| bill splitting | clarified | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| notification preview | original | 5/5 | 5/5 | 0/5 | 5/5 | 0/5 |
| notification preview | clarified | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |

What stands out:

- **"Done" and green tests said nothing about which runs were right.** Both were 40 of 40; every hidden check
  passed in 34.
- **Every failure was on the vague rule.** Core checks passed in all 40 runs.
- **It's mostly one task.** Preview went from 0/5 to 5/5. The job log's 9/10 to 10/10 is one run, within noise.
  Bill splitting was 5/5 both ways, because the agent's default already matched the clarified rule. A clarification
  only helps where the default guess is wrong.

**The clearest case.** The original preview ticket says: when the message is longer than `limit`, cut it after the
last whole word that fits and add `…` instead of `...`. The clarified ticket adds one sentence:

```diff
+   The `…` counts toward `limit`: a preview is never longer than `limit` characters.
```

The same input, `preview("Running late, can you save me a seat near the front?", limit=29)`, run against the code
each run left behind:

| runs | output | length | within 29? |
|---|---|---|---|
| original, all 5 | `Running late, can you save me…` | 30 | no |
| clarified, all 5 | `Running late, can you save…` | 27 | yes |

"Fit the words, then add the `…`" is a fair reading of the original sentence, and the agent's own tests encoded the
same reading, so they passed. The code from all 10 preview runs, with the tests each run wrote, is in
`results/artifacts/preview/`.

**Other setups guess differently.** An earlier job-log run with the original ticket, across several agents and
models in a different harness (`results/baseline-joblog-variant-a.jsonl`, 31 completed runs), failed the start-order
check in 30 of 31; this setup failed it in 1 of 10. That compares whole setups, harness and model together, so treat
it as a reason to test your own setup, not as a model comparison. Those rows used an earlier, weaker version of that
check and are not regraded.

## What this can't tell you

- **One agent setup.** Every run is the same Hermes profile, model and reasoning effort. Nothing here ranks models
  or agents.
- **Small numbers, mostly one task.** 5 of the 6 failures are the same preview task repeated. A difference of one or
  two runs is noise.
- **Three small tasks, written by us.** We chose where to leave the ambiguity, so the clarified checks are where we
  expected misses. Nothing here says how often real tickets are ambiguous, or how agents do on large codebases.
- **"Vague" isn't "unknown".** In the preview and job-log tasks the seed's docstring already stated the intended
  rule while the seed code contradicted it. So this measures restating a rule in the ticket, not supplying intent the
  agent had no way to know.
- **"Clarified" means a sentence or two.** Longer specs, examples and back-and-forth questions weren't tested.
- **Hidden checks are a finite test suite.** Passing them isn't proof of correctness. The hidden checks were
  tightened after the runs, and every run was regraded with the final version.
- **Order and time.** Runs went one after another over about 75 minutes against a hosted model, with A always before
  B within a pair, so order effects aren't ruled out.

## Reproduce

Python 3.9 or later, standard library only.

```bash
python3 selfcheck.py                              # graders pass the reference and fail exactly the vague rule
python3 summarize.py results/results.jsonl --md   # the results table
python3 make_chart.py                             # chart.json, chart.svg and chart-print.svg
```

**Test your own agent:** copy `tasks/<task>/variant-a` (or `variant-b`) to a fresh folder outside this repo, tell
the agent "Read TASK.md and do what it asks", then run `python3 grade.py <task> <folder>`. Never give the agent the
`grader/` folder. Grading imports and runs the agent's code, so grade inside a disposable container with no
credentials. `run_hermes.py` is the adapter used for these runs; `results/manifest.json` records the setup and
every run.

Black Axe Research · 2026-12-18 · Sherief Elsowiny
