<!-- study: 06 | date: 2026-12-25 -->
# Fitting a 35B model on a 48 GB Mac: cut experts, or compress harder?

*Quick study, not pre-registered.*

## TL;DR
- The uncut 4-bit copy of Qwen4-35B-A3B fit (37.0 GiB) and passed 15 of 16 coding steps (middle of three runs). The
  smaller copies matter if you need that memory for something else.
- Plain 3-bit compression passed 1 of 16, then 0 of 5, mostly by running out of time, so we stopped it.
- Cutting a quarter of the experts (parts of the model) passed 14. Calibrated 3-bit (compression tuned on sample text)
  passed 13 and used 1.9 GiB less. Too close to call.
- One app, one machine.

![Chart](chart.svg)

## What it means for you
- **Everyday users:** "3-bit" copies of the same model can behave very differently.
- **Developers:** do not assume a plain 3-bit copy works. A copy calibrated on similar work did here; test on your own tasks.
- **Small teams:** we could not separate cutting from calibrated 3-bit on this app.

## What we tested
- Uncut 4-bit (Q4_K_M), cut to 192 of 256 experts at 4-bit, plain 3-bit (Q3_K_M), and calibrated 3-bit.
- The cut: experts were scored on coding text (2 x 512 samples of evol-codealpaca) and the lowest 64 removed in every
  layer, using REAP, a published method. Others have published cut copies of this model.
- Calibrated 3-bit was tuned on coding text from the same set used to score experts, then tested on coding. The cut
  copy had no such calibration step.
- llama.cpp b13368 made every copy, leaving out the draft-prediction layer. Reasoning effort low, 131,072-token context.
- Each copy built a small command-line app in 16 steps inside a coding tool, checked by hidden tests. A step passed if the
  tests passed and the model finished within 40 turns and 20 minutes. Every failed step was replaced with working code
  before the next one.
- MacBook Pro M5 Pro, 48 GB.
- The rule, written privately before testing: a copy wins if its middle run passes at least 2 more of 16 than the other's, with
  memory within 10%. Calibrated 3-bit was added after seeing the first results.

## Results (steps passed of 16)
| Copy | File size | Memory loaded | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| Uncut, 4-bit | 33.1 GiB | 37.0 GiB | 15 | 15 | 14 |
| Cut, 4-bit | 28.5 GiB | 32.4 GiB | 15 | 13 | 14 |
| Uncut, 3-bit | 26.5 GiB | 30.5 GiB | 1 | 0 of 5 run | not run |
| Uncut, 3-bit, calibrated | 26.5 GiB | 30.5 GiB | 14 | 13 | 13 |

By our rule: the cut copy beats plain 3-bit (at 6% more memory), and there is no winner between the cut copy and
calibrated 3-bit. Uncut 4-bit uses over 10% more memory than each of the others, so the rule does not compare it.

- Calibrated 3-bit missed steps 12 and 15 in all three runs. The cut copy passed step 15 every time and step 12 twice.
- Of the cut copy's 6 failed steps, 4 hit the turn limit and 2 failed tests. Of uncut 4-bit's 4, 1 hit the turn limit and 3 failed tests.
- Plain 3-bit hit the 20-minute limit on 20 of 21 steps, calibrated 3-bit on 8 of 48. Neither 4-bit copy hit it.
- Counting hidden tests alone: uncut 4-bit 15, 16, 14; cut 16, 14, 16; plain 3-bit 3, then 0 of 5; calibrated 15, 15, 14.
- In one extra sample, plain 3-bit repeated itself in its reasoning until it hit the output limit. The uncut 4-bit copy
  finished the same task in 1,286 tokens.
- All four copies generated about 65 tokens a second (one short request each).
- We stopped plain 3-bit after 5 misses in its second run; its middle score could not have passed 11.
- One uncut 4-bit run overflowed a 65,536-token context. We raised the context and did not count that run.

![Every step of every run](runs.svg)

## What this can't tell you
- Whether this holds for other apps or kinds of work. The steps build on each other; they are not 16 separate tasks.
- Whether cutting loses anything against uncut 4-bit: 14 and 15 are too close to call.
- Why plain 3-bit ran out of time. We saw it repeat itself in one separate sample.

## Reproduce
`results/` has the expert-scoring and cutting scripts, their tests, and each counted step's pass, time and cost. Server
logs, memory and speed readings and the uncounted run are not included. The app and tests are the ones from study 05.
Model revision: `c93e56b88723044caa5fb44d752795e41f7a0cc8`.

```bash
cd results && mkdir calib
pip install -r requirements.txt
python3 make_calib.py TRAIN.jsonl                     # evol-codealpaca
python3 measure.py MODEL_DIR calib/code-a.jsonl a.npz
python3 measure.py MODEL_DIR calib/code-b.jsonl b.npz
python3 cut.py MODEL_DIR CUT_DIR 192 a.npz b.npz
python3 view.py MODEL_DIR VIEW_DIR                    # repeat for CUT_DIR
```

Then, with llama.cpp: convert each view with `convert_hf_to_gguf.py VIEW_DIR --outtype bf16 --no-mtp`, and run
`llama-quantize` for Q4_K_M or Q3_K_M. For the calibrated copy, first run
`llama-imatrix -m q4.gguf -f code-a.txt -o imatrix.gguf --chunks 200 -c 512` and pass `--imatrix imatrix.gguf` to
`llama-quantize` (`code-a.txt` is the text of the first sample). Serve a copy with
`llama-server -c 131072 --jinja`, set `KIT_EFFORT=low`, and run the study 05 scripts against it.

Black Axe Research · 2026-12-25 · Sherief Elsowiny
