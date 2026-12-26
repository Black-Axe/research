#!/usr/bin/env python3
"""`cut.py MODEL OUT KEEP SCORES.npz [SCORES.npz ...]`: keep the KEEP best-scoring experts in every layer (REAP).

Scores from several passes are pooled by how often each expert was used. Only the two expert tensors and the router
rows change, plus num_experts in config.json. Draft heads (mtp.*) and the vision encoder are copied as they are.
"""
import json, re, shutil, sys
from pathlib import Path

import mlx.core as mx
import numpy as np

SLICED = re.compile(r"language_model\.layers\.(\d+)\.mlp\.(experts\.gate_up_proj|experts\.down_proj|gate\.weight)$")


def kept(scores, keep):
    reap, count = sum(s["reap"] * s["count"] for s in scores), sum(s["count"] for s in scores)
    pooled = reap / np.maximum(count, 1)
    return [np.sort(np.argsort(-row, kind="stable")[:keep]) for row in pooled]


def cut(model, out, keep, scores):
    model, out = Path(model), Path(out)
    picks = kept(scores, keep)
    config = json.loads((model / "config.json").read_text())
    text = config.get("text_config", config)
    experts = text["num_experts"]
    assert len(picks) == text["num_hidden_layers"] and keep < experts == picks_width(scores)
    out.mkdir()  # never writes over an earlier cut
    weight_map, total, changed = {}, 0, 0
    for shard in sorted(model.glob("*.safetensors")):
        tensors = mx.load(str(shard))
        for name, value in tensors.items():
            m = SLICED.search(name)
            if m:
                assert value.shape[0] == experts, (name, value.shape)
                tensors[name] = mx.take(value, mx.array(picks[int(m[1])]), axis=0)
                changed += 1
            weight_map[name] = shard.name
            total += tensors[name].nbytes
        mx.save_safetensors(str(out / shard.name), tensors, metadata={"format": "pt"})
        del tensors
        mx.clear_cache()
        print(shard.name, flush=True)
    assert changed == 3 * len(picks), f"changed {changed} tensors, expected {3 * len(picks)}"
    text["num_experts"] = keep
    (out / "config.json").write_text(json.dumps(config, indent=2))
    (out / "model.safetensors.index.json").write_text(json.dumps({"metadata": {"total_size": total}, "weight_map": weight_map}))
    (out / "kept-experts.json").write_text(json.dumps([p.tolist() for p in picks]))
    for extra in ["LICENSE", "generation_config.json", "tokenizer_config.json", "tiktoken.model"]:
        if (model / extra).exists():
            shutil.copy(model / extra, out / extra)
    if (model / "tokenizer-compat").exists():
        shutil.copytree(model / "tokenizer-compat", out / "tokenizer-compat")


def picks_width(scores):
    return scores[0]["reap"].shape[1]


if __name__ == "__main__":
    model, out, keep, *files = sys.argv[1:]
    cut(model, out, int(keep), [np.load(f) for f in files])
