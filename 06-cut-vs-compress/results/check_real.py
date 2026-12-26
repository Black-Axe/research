#!/usr/bin/env python3
"""`check_real.py MODEL`: on real weights, is the scoring wrapper the same as the plain block, and are its scores right?

Per layer: wrapped output against native output, and the wrapper's summed score against one computed directly from
the raw checkpoint tensors (no switch_mlp, no weight renaming).
"""
import json, sys
from pathlib import Path
import mlx.core as mx
import numpy as np
from tokenizers import Tokenizer
import measure

MODEL = sys.argv[1]
raw = measure.Checkpoint(MODEL)
Real = measure.Scored
rows = []


class Check(Real):
    def __init__(self, block):
        super().__init__(block)
        self.layer = len(rows)

    def __call__(self, x):
        b = self.block
        native = b(x)
        before = self.total.sum()
        out = super().__call__(x)
        prefix = f"{measure.PREFIX}layers.{self.layer}.mlp.experts."
        w = raw.load([prefix + "gate_up_proj", prefix + "down_proj"])
        gate_up, down = w[prefix + "gate_up_proj"], w[prefix + "down_proj"]
        flat = x.reshape(-1, x.shape[-1])
        probs = mx.softmax(b.gate(flat), axis=-1, precise=True)
        picks = np.array(mx.argsort(-probs, axis=-1)[:, :b.top_k])
        p = np.array(probs.astype(mx.float32))
        half = gate_up.shape[1] // 2
        mine = 0.0
        for e in np.unique(picks):
            where = np.nonzero((picks == e).any(axis=1))[0]
            h = flat[mx.array(where)]
            g = gate_up[int(e)]
            y = (mx.sigmoid(h @ g[:half].T) * (h @ g[:half].T) * (h @ g[half:].T)) @ down[int(e)].T
            size = np.array(mx.sqrt(mx.sum(mx.square(y.astype(mx.float32)), axis=-1)))
            score = p[where, e]
            if b.norm_topk_prob:
                score = score / np.take_along_axis(p[where], picks[where], axis=1).sum(axis=1)
            mine += float((size * score).sum())
        theirs = self.total.sum() - before
        diff = mx.abs(out.astype(mx.float32) - native.astype(mx.float32)).max()
        scale = mx.abs(native.astype(mx.float32)).max()
        rows.append((float(diff / scale), abs(theirs - mine) / mine, len(np.unique(picks))))
        print(f"layer {self.layer}: output diff {rows[-1][0]:.2e}, score diff {rows[-1][1]:.2e}, "
              f"experts used {rows[-1][2]}", flush=True)
        raw.release()
        return native


measure.Scored = Check
tok = Tokenizer.from_file(str(Path(MODEL) / "tokenizer-compat/tokenizer.json"))
text = Path("calib/code-a.jsonl").read_text().splitlines()
samples = [tok.encode(json.loads(t)["text"]).ids[:128] for t in text[:1]]
measure.run(MODEL, samples)
print("WORST output diff %.2e, score diff %.2e, layers %d" % (max(r[0] for r in rows), max(r[1] for r in rows), len(rows)))
print("CHECK DONE")
