#!/usr/bin/env python3
"""Run both tool sets on the 16-step app, alternating which goes first, up to a $8 estimated-cost cap."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "hard"))
import run, run_hard, kit

ARMS = {"four": "Bash,Read,Edit,Write", "all": "default"}
spent = lambda: sum(json.loads(l)["dollars"] or 0 for f in HERE.glob("new-runs/*/results.jsonl") for l in f.read_text().splitlines())

(HERE / "new-runs").mkdir(exist_ok=True)
for model, name, n in (("claude-haiku-5-5", "haiku", 3), ("claude-sonnet-5-6", "sonnet", 2)):
    for i in range(1, n + 1):
        for arm in (("four", "all") if i % 2 else ("all", "four")):
            for part, study in (("a", run.study), ("b", run_hard.study)):
                if spent() >= 8:
                    sys.exit(f"STOPPED at the cap, ${spent():.2f}")
                kit.TOOLS = ARMS[arm]
                study(model, HERE / "new-runs" / f"{name}-{arm}-{i}-{part}")
print(f"DONE ${spent():.2f}")
