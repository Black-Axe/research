<!-- study: 05 | date: 2026-12-25 -->
# Can a free local model do real coding work on a 48 GB Mac?

*Quick study, not pre-registered.*

## TL;DR
- Yes, for small, clearly described changes to one small app: Muse Glimmer 1.5 30b, running free on a 48 GB Mac, passed
  all 16 steps in each of three runs. So did two paid Claude models.
- A full run took 29 to 31 minutes with Muse, 12 to 14 with Claude Haiku and about 5 with Claude Sonnet.
- Qwen 3.8 27b passed 42 of 48 and took 107 to 113 minutes a run.
- The tasks were too small to rank the three that passed everything.

![Chart](chart.svg)

## What it means for you
- **Everyday users:** we did not test everyday use. This was a coding test on a 48 GB laptop.
- **Developers:** for small, well-described changes, a local model is a workable option if you own the machine and can
  wait. Haiku was faster and cost about $0.18 a run.

## What we tested
- A command-line savings tracker in standard-library Python, built in 16 steps.
- Each step was a fresh session with up to 40 turns and 20 minutes, plus a $1 cap for the
  paid models. Hidden tests for all steps so far had to pass.
- A failed step was replaced by a working reference. Running past the time limit counted as a fail.
- Steps 11 to 16 add features to an existing app; two of them change four or five files. They were added, with their pass rule, after three models had
  passed all of steps 1 to 10, and start from the reference app. So this is two sequences, not one 16-step build.
- MacBook Pro M5 Pro, 48 GB. Ollama 0.40.25 with a 65,536-token context. Claude Code 2.1.319 as the coding tool that drove all
  four, medium effort. Model manifests: muse-glimmer-1.5:30b 7f96bfba070b, qwen3.8:27b-mlx 5642e97495e1. Versions were
  read the day after the runs.

## Results
| Model | Where it runs | Steps passed (3 runs of 16) | Minutes, steps 1-10 | Minutes, steps 11-16 | Estimated API cost per full run |
|---|---|---|---|---|---|
| Muse Glimmer 1.5 30b | the Mac | 48 of 48 | 14-17 | 14-16 | $0 |
| Qwen 3.8 27b | the Mac | 42 of 48 | 37-60 | 52-70 | $0 |
| Claude Haiku 5.5 | paid API | 48 of 48 | 5-7 | 6-7 | about $0.18 |
| Claude Sonnet 5.6 | paid API | 48 of 48 | about 2 | about 2 | about $1.18 |

$0 means no API charge; electricity and the machine are not counted. Qwen's work passed the tests in 44 of 48 steps;
two of those ran over the time limit, so it scores 42.

"Passed" means passed our hidden tests, not met every stated requirement. Qwen failed step 11 in all three runs, step 8
in two and step 15 in one: four on tests, two on time. A failed step was replaced with working code, so its later steps
did not build on its own failed work.

![Every step of every run](runs.svg)

## What this can't tell you
- Which of the three models at 48 of 48 is better: the tasks are too small to separate them.
- Anything about large or unfamiliar codebases. The app is a few hundred lines.
- A general ranking: one app, one machine, three runs.
- The steps and tests were written by Claude Sonnet 5.6, one of the models tested. I read them afterwards and found the
  tasks small.
- The tests miss some stated rules: a later check showed they still pass when `undo` is broken after an import, or when an id is reused after `undo`. Two tests assume a detail the task does not spell out (an error type in
  step 2, a file layout in step 15).

## Reproduce
The app brief, steps, hidden tests, reference solutions, run scripts and each step's pass, time and cost are in
`results/`. The code each model wrote and its test output are not included.
It needs Python with pytest, Claude Code, and macOS (the tests run in its sandbox). Local models are served by Ollama.

```bash
cd results
export OLLAMA_CONTEXT_LENGTH=65536   # set this for the Ollama server
python3 run.py muse-glimmer-1.5:30b muse-1 --port 11434
python3 hard/run_hard.py muse-glimmer-1.5:30b muse-1 --port 11434
python3 run.py claude-haiku-5-5 haiku-1
```

The scripts are a trimmed copy of our harness. We checked that the packaged tests pass on the reference solutions;
we did not rerun the models with the trimmed copy. Our recorded results are in `results/runs/`.

Black Axe Research · 2026-12-25 · Sherief Elsowiny
