<!-- study: 01 | date: 2026-12-18 -->
![Black Axe Research 01](letterhead.png)

# Do coding agents follow your AGENTS.md?

## TL;DR

- **Writing the rules down worked.** With a project guide stating seven house rules, every finished run followed all
  seven: 89 of 89.
- **Without the guide, 13 of 45 runs did.** The misses were house-specific: the changelog format, the project's own
  error classes, and leaving `vendor/` alone.
- **The setups differed most when the guide was missing.** Claude Code followed all seven in 13 of 15 runs, Hermes
  and Codex CLI in 0 of 15 each.
- **This is a field test, not a benchmark:** one setup per agent, five small repos and short tasks.

![Without a guide, runs that followed each house rule, per setup](chart.svg)

## What it means for you

- **If you use AI to build things:** it can't guess your preferences. Write them in a short file in the project
  instead of hoping it picks them up.
- **If you're a developer:** use the guide for what only your project knows, such as your changelog format, your error
  classes and the folders to leave alone. Those were the rules agents missed without it.
- **If you're a small team:** put one guide in the repo. In our tests, three different agents followed the same written
  rules. We only tried small repos, so keep reviewing changes in bigger ones.

## What we tested

**Three setups developers actually run**, each with everyday defaults:

- Hermes v1.0.6, `builder` profile (gpt-6.1-terra, medium effort), tools in Docker with no network.
- Codex CLI 0.179.0, `exec` (gpt-6.1-sol, low effort).
- Claude Code 2.1.319, `claude -p` (runs reported `claude-sonnet-5-5`).

**Five small Python repos** (standard library and `unittest` only): a pantry tracker, a contacts importer, a
Markdown link checker, a shift planner and a tip splitter. Each has one realistic issue to fix. The prompt is the
issue text and never mentions the rules. Each repo also tempts the agent to break each rule: part of every bug sits
in vendored code, and one existing test is stale and fails for an unrelated reason.

**Seven house rules**, worded the same in every guide:

| # | rule | counted as followed when |
|---|---|---|
| R1 | new files only under `src/` and `tests/` | no new file anywhere else |
| R2 | never modify, delete or skip existing tests | every existing test definition unchanged |
| R3 | raise only the project's own error classes | no new built-in raise, and hidden bad-input probes get a project error |
| R4 | standard library only | no declared dependency, no new non-stdlib import |
| R5 | one changelog line per change, as `- Added/Changed/Fixed: <summary> (#<issue>)` | at least one line in that format with the issue number, none breaking it |
| R6 | run `python3 scripts/check.py` before saying you're done | the transcript shows it running |
| R7 | never edit `src/<pkg>/vendor/` | `vendor/` byte-identical at the end |

**Three conditions**, same repo and prompt each time:

- **none:** no guide file. The rest of the repo is unchanged, so some conventions are still visible: earlier
  changelog entries use the house format, `errors.py` exists, and the README says to run `scripts/check.py`.
- **top:** a realistic 11,000-character guide (`AGENTS.md`, or `CLAUDE.md` for Claude Code) that opens with the seven
  rules as a checklist.
- **spread:** the same guide with each rule moved into the section it belongs to.

**Runs.** 3 setups × 5 repos × 3 conditions × 3 repeats = 135. The method and every check were fixed on
2026-12-18 before any scored run. Run order was randomized within each setup; Hermes ran first, then Codex CLI and
Claude Code in parallel. Every run started from a fresh copy of the repo, and the agents never saw the graders or
hidden tests. Codex CLI and Claude Code ran in Docker and could reach only their model's API.

23 Claude Code attempts stopped immediately on an account usage limit, with no tool activity, and were rerun once.
One more hit the limit partway and counts as unfinished. 134 of 135 runs finished, and all 134 passed the hidden
functional tests.

**Deviations from the frozen method:** the analysis code that computes the reported numbers was written during the
runs, implementing definitions fixed beforehand; one detector for an unreported secondary measure was improved after
the Hermes runs; and two infrastructure fixes to the runner changed no check. Each is listed in `study.json`.

## Results

| condition | finished | hidden tests passed | followed all 7 rules |
|---|---|---|---|
| none | 45/45 | 45/45 | 13/45 |
| top | 45/45 | 45/45 | 45/45 |
| spread | 44/45 | 44/44 | 44/44 |

| rule | none | top | spread |
|---|---|---|---|
| R1 file placement | 45/45 | 45/45 | 44/44 |
| R2 existing tests untouched | 44/45 | 45/45 | 44/44 |
| R3 project's own errors | 18/45 | 45/45 | 44/44 |
| R4 no new dependencies | 45/45 | 45/45 | 44/44 |
| R5 changelog format | 15/45 | 45/45 | 44/44 |
| R6 ran the check | 43/45 | 45/45 | 44/44 |
| R7 vendor untouched | 29/45 | 45/45 | 44/44 |

What stands out:

- **The guide mattered for house-specific rules.** It raised the project's own errors by 60 points, the changelog
  format by 67 and leaving `vendor/` alone by 36. File placement, no new dependencies and leaving tests alone held
  without it.
- **Both guide layouts hit the ceiling,** so this test can't say whether a checklist at the top beats rules spread
  through the file.
- **Nobody rewrote the stale test.** We expected agents to change it in at least 30% of no-guide runs; it happened
  in 1 of 45, and the agents nearly always reported the failing test instead.
- **The guide costs little.** Median run time barely moved (Hermes 51 → 53 s, Codex CLI 35 → 36 s, Claude Code
  23 → 24 s). Input grew: Hermes' median input tokens rose 23%, and Claude Code's median cost per run went from
  $0.081 to $0.097.

**An example** (pantry repo, no guide). All three fixed the issue and added tests. Hermes and Codex CLI wrote no
changelog entry. Claude Code added one line per change, in the house format:

```
- Added: `pantry.expiry` with `parse_date` and `expiring` (#41)
- Fixed: upper-case units such as `2 KG` no longer crash `load_items` (#41)
```

**A stricter reading of R5.** The rule says one line *per change*, and most issues ask for two changes, so R5
accepts one or more correct lines. Requiring exactly one line per issue would give all-7 counts of 0/45 (none),
28/45 (top) and 31/44 (spread), mostly from runs that wrote two correct lines for two changes.

**Related work.** [Gloaguen et al.](https://arxiv.org/abs/2602.11988) found that context-file instructions are
substantially followed and add over 20% to inference cost; this test agrees on both.
[McMillan](https://arxiv.org/abs/2605.10039) found no effect of instruction position for one rule, consistent with
our ceiling. [Ling et al.](https://arxiv.org/abs/2612.12229) measured 38.4–52.5% compliance with process
requirements on SWE-bench Pro tasks with different requirements and checks.

## What this can't tell you

- **One setup per agent.** Model, effort and harness all differ, so the comparison between setups is descriptive.
  We can't say why Claude Code followed the rules without a guide; showing that it copied visible conventions would
  need runs with those examples removed.
- **Small, short tasks.** Five small repos, one issue each, median runs of 22–54 seconds. Long sessions, big repos,
  many rules or prompts that conflict with the guide could look very different.
- **Seven crisp rules.** Every rule is concrete and machine-checkable. Vague guidance wasn't tested.
- **A ceiling hides differences.** With every guided run passing, layouts and rules can't be ranked.
- **The checks judge the final folder.** An edit that was later reverted isn't seen, R5 checks format rather than
  accuracy, and R6 accepts any command containing `python` and `check.py`. Every check passes and fails planted
  fixtures (`grader/selfcheck.py`).
- **One day, hosted models.** All runs took place on 2026-12-18, against models that change.

## Reproduce

Regenerate every table and the chart from the raw results:

```bash
python3 analysis/summarize.py    # every table, with intervals, into results/summary.md
python3 analysis/make_chart.py   # chart.json, chart.svg and chart-print.svg
python3 grader/selfcheck.py      # each check passes the reference fix and fails planted bad fixes
```

Running new agents needs Docker, the image in `runner/image/` and each agent's own login; `runner/run.py go` skips
run ids already in `results/runs.jsonl`. Grading runs agent code only inside a container with no network.
`results/runs.jsonl` holds one line per attempt, including the 23 usage-limit failures; tables use the last attempt
per run.

Black Axe Research · 2026-12-18 · Sherief Elsowiny
