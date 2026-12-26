#!/usr/bin/env python3
"""`make_calib.py TRAIN.jsonl`: two disjoint samples of 512 coding examples (instruction + answer) in calib/."""
import json, random, sys

rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
random.Random(0).shuffle(rows)
print(len(rows), sorted(rows[0]))
for name, part in (("code-a", rows[:512]), ("code-b", rows[512:1024])):
    with open(f"calib/{name}.jsonl", "w") as f:
        for r in part:
            f.write(json.dumps({"text": r["instruction"] + "\n\n" + r["output"]}) + "\n")
