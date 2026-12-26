#!/usr/bin/env python3
"""Rebuild the results table from runs/*/results.jsonl."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
print("| Model | Tools | Steps passed | Total estimated cost | Per passed step |\n|---|---|---|---|---|")
for model in ("haiku", "sonnet"):
    for arm, label in (("four", "4"), ("all", "default")):
        rows = [json.loads(l) for f in HERE.glob(f"runs/{model}-{arm}-*/results.jsonl") for l in f.read_text().splitlines()]
        ok, cost = sum(r["passed"] for r in rows), sum(r["dollars"] or 0 for r in rows)
        print(f"| {model} | {label} | {ok} of {len(rows)} | ${cost:.3f} | {100 * cost / ok:.2f} cents |")
