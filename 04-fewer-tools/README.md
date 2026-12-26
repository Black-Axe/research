<!-- study: 04 | date: 2026-12-25 -->
# Does giving a coding agent fewer tools make it cheaper?

*Quick study, not pre-registered.*

## TL;DR
- Four tools instead of Claude Code's default set cost less: 10% less per passed step for Haiku, 14% for Sonnet.
- Four tools passed at least as many steps: Haiku 48 of 48 against 46, Sonnet 32 of 32 both ways.
- On total cost alone Haiku's saving was 6%. One small app and only two or three runs.

![Chart](chart.svg)

## What it means for you
- **Developers:** if a job only needs to read, edit and run code, try listing just those tools and compare the cost.
- **Everyday users:** we did not test chat use.

## What we tested
- Four tools (run commands, read, edit, write) against the default set.
- A command-line savings app in 16 steps, checked by hidden tests. Same model, effort (medium) and runner.
- Three runs per tool set for Haiku 5.5, two for Sonnet 5.6. We alternated which tool set ran first.
- The rule, written privately before any run: fewer tools wins if cost per passed step is lower and it passes at least
  as many steps.

## Results
| Model | Tools | Steps passed | Total estimated cost | Per passed step |
|---|---|---|---|---|
| Haiku 5.5 | 4 | 48 of 48 | $0.56 | 1.16 cents |
| Haiku 5.5 | default | 46 of 48 | $0.59 | 1.29 cents |
| Sonnet 5.6 | 4 | 32 of 32 | $2.37 | 7.4 cents |
| Sonnet 5.6 | default | 32 of 32 | $2.75 | 8.6 cents |

![Every step of every run](runs.svg)

## What this can't tell you
- Whether the saving holds for other apps, longer sessions or other coding tools.
- That fewer tools is more reliable. Two missed steps are too few to say.
- What you would be billed. Costs are Claude Code's own estimates.

## Reproduce
`results/` has the app brief, steps, hidden tests, reference solutions, run scripts and each step's pass, time and
cost. The code each model wrote is not included. It needs Python with pytest, Claude Code and macOS.

```bash
cd results
python3 summarize.py     # the results table, from the recorded runs
python3 run_tools.py     # new runs, into new-runs/
```

Black Axe Research · 2026-12-25 · Sherief Elsowiny
