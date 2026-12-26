<!-- study: 07 | date: 2026-12-25 -->
# Can a free local model build a small iPhone app on a 48 GB Mac?

*Quick study, not pre-registered.*

## TL;DR
- Yes, when the work was split into 12 written steps: Muse Glimmer 1.5 30b, running free on a 48 GB Mac, passed all 12 build steps in each of
  three runs. Claude Sonnet did too, and Claude Haiku passed 12, 12 and 11.
- Qwen 3.8 27b passed 10, 8 and 10, and took about two hours a run.
- A run took 36 to 38 minutes with Muse, 8 to 22 with Sonnet and 24 to 27 with Haiku.
- The app was small and every step was spelled out. No local model tried to build it in one go.

## What it means for you
- **Developers:** for a small app built in clearly written steps, Muse is worth a try if you can wait and already own the machine.
- **Everyday users:** we did not test building an app from a casual description.

## What we tested
- A water-tracking app in SwiftUI, built in 12 steps. Each step was a fresh session with up to 40 turns and 20 minutes.
- A step passed if the app built, the hidden checks for all steps so far passed, and the model finished within both limits.
  A failed step was replaced with working code before the next one.
- The steps and checks were written by a model we did not test, and frozen before any model was run on them.
- The rule, written privately before testing: one model is better only if its middle run passes at least 2 more steps.
- Claude Code drove the models at medium effort. MacBook Pro M5 Pro, 48 GB; local models served by Ollama.

## Results
| Model | Where it runs | Steps passed, three runs (of 12) | Minutes a run | Estimated API cost a run |
|---|---|---|---|---|
| Muse Glimmer 1.5 30b | the Mac | 12, 12, 12 | 36-38 | $0 |
| Qwen 3.8 27b | the Mac | 10, 8, 10 | 103-122 | $0 |
| Claude Haiku 5.5 | paid API | 12, 12, 11 | 24-27 | about $0.34 |
| Claude Sonnet 5.6 | paid API | 12, 12, 12 | 8-22 | about $2.25 |

By our rule, Muse, Haiku and Sonnet are each better than Qwen, by the smallest margin the rule allows. All three had a median of 12 of 12, so this test did not separate them. That does not show they are equally good.

The paid models ran on a Claude subscription. Costs are Claude Code's own estimates, not bills: $0.33 to $0.36 a run
for Haiku and $2.09 to $2.39 for Sonnet. $0 means no API charge; the machine and power are not counted.

- Qwen missed 8 steps over three runs: 2 ran out of time, 3 reached the turn limit and 3 failed a check or did not
  build. Haiku's one miss was a failed check. After each miss, working code written with the tasks replaced the model's,
  so Qwen's 10 of 12 does not mean it built 10/12 of a working app on its own.
- The check for pausing the app's drink reminders across midnight failed in two Qwen runs and one Haiku run.
- "Passed" means passed our checks. The checks test the app's logic; nobody judged how the screens look.

![Every step of every run](runs.svg)

## Second test: the whole app in one go
Same requirements, one session from an empty app, scored by how many of the 12 checks pass. Paid models only.

| Model | Checks passed, three runs (of 12) |
|---|---|
| Claude Haiku 5.5 | 10, 12, 11 |
| Claude Sonnet 5.6 | 12, 12, 12 |
| Claude Opus 5.6 | 12, 12, 12 |

The middle runs are 11, 12 and 12, so by the same two-point rule there is no winner.

We then tried low and high effort, three runs each. All low-effort runs finished: Sonnet and Opus passed 12 every time,
Haiku 12, 11 and 12. A usage limit cut off 3 of the 9 high-effort runs (two Haiku, one Opus). The six that finished
passed 12. Sonnet and Opus passed every check at both low and high effort, so this app shows no gain from higher effort. Only one Haiku run finished at high, too few to judge.

## What this can't tell you
- A general ranking: one app, one Mac, three runs.
- Anything about large or existing codebases, or interface design.
- Speed differences between machines. Some runs shared the Mac with other runs, so treat minutes as rough. No missed step happened while the extra paid
  runs were going.
- The one-go and effort tests were added after the step results began coming in, reusing the same two-point rule. No
  local model took them.

## Data
`results/` has the tasks, checks, working code, starter app and each run's scores, times and estimated costs. The run
scripts and the code each model wrote are not included yet.

Black Axe Research · 2026-12-25 · Sherief Elsowiny
