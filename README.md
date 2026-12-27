# Black Axe™ Research

Small, independent tests of AI tools, models and hardware, for the people who use them. Each study asks one practical
question, shows the numbers, and says plainly what it can't tell you. The code and results are in each folder.

Read them on [blackaxe.ai/research](https://blackaxe.ai/research/).

| # | Question | Type | Answer |
|---|---|---|---|
| 01 | [Do coding agents follow your AGENTS.md?](01-agents-md/README.md) | Quick | With a project guide stating seven rules, 89 of 89 finished runs followed all seven. Without it, 13 of 45 did. |
| 02 | [Does a clearer ticket turn "done" into "done right"?](02-clear-tickets/README.md) | Quick | The agent said “done” in 40 of 40 runs and 34 were right. All 6 misses were on the one rule the ticket left vague. |
| 03 | [Does keeping an AI model on an external drive slow it down?](03-external-drive/README.md) | Full, pre-registered | A cold call from the Samsung T7 took a median 3.7 times as long as a warm call. Once warm, median writing speed was within 1% of the internal SSD. |
| 04 | [Does giving a coding agent fewer tools make it cheaper?](04-fewer-tools/README.md) | Quick | Four tools instead of Claude Code’s default set lowered estimated cost per passed step for both models, with at least as many steps passed. |
| 05 | [Can a free local model do real coding work on a 48 GB Mac?](05-local-coding/README.md) | Quick | Muse Glimmer 1.5 30b passed all 16 coding steps in each of three runs on a 48 GB Mac. Haiku and Sonnet also passed every step. |
| 06 | [Fitting a 35B model on a 48 GB Mac: cut experts, or compress harder?](06-cut-vs-compress/README.md) | Quick | For Qwen4-35B-A3B, calibrated 3-bit passed 13 of 16 steps in the middle run. Plain 3-bit passed 1 of 16, then 0 of 5 before testing stopped, mostly by running out of time. |
| 07 | [Can a free local model build a small iPhone app on a 48 GB Mac?](07-iphone-app/README.md) | Quick | Muse passed all 12 build steps in each of three runs on a 48 GB Mac. Sonnet did too. The water-tracking app was small and every step was spelled out. |

**How far to trust these.** They are small tests, not benchmarks. A full study fixes its method and scoring, signed,
before any scored run. A quick study is not pre-registered, so treat its answer as a first look.

Black Axe Research · Sherief Elsowiny

Black Axe™ and Black Axe Tech™ are trademarks claimed by Sherief Elsowiny.
