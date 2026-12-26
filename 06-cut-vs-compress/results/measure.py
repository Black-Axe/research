"""Score every expert of Qwen4-35B-A3B on a Mac, one layer in memory at a time.

The score is REAP (CerebrasResearch/reap, src/reap/pruning_metrics.py): for each expert, the mean over the tokens
routed to it of  ||expert output||2 * router weight  (router weights renormalised over the chosen experts, which is
what this model does at run time). The shared expert is not scored. Nothing is cut here.

    python measure.py MODEL_DIR CALIBRATION.jsonl OUT.npz     # one {"text": ...} per line
    python measure.py MODEL_DIR --ask "The capital of France is"   # next-token check, no scoring
"""
import argparse
import json
import math
import struct
import sys
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from mlx.utils import tree_flatten
from mlx_vlm.models.qwen3_5.language import _create_qwen3_5_ssm_mask
from mlx_vlm.models.qwen4_moe.config import TextConfig
from mlx_vlm.models.qwen4_moe_text.qwen4_moe_text import LanguageModel
from mlx_vlm.models.qwen4_exp.language import QSAKVCache, _create_qwen4_exp_attention_mask
from mlx_vlm.models.qwen4_exp.qwen4_exp import move_expert_projection, split_expert_projection

PREFIX = "model.language_model."
NGRAM = ".ple.ple_embedding.ngram_embedding."
NGRAM_CONSTANTS = ("layer_multipliers", "ngram_heads_offsets", "ngram_heads_vocab_sizes")


class Checkpoint:
    """Reads tensors by name from a folder of safetensors files. Only data is read; no code from the folder runs."""

    def __init__(self, folder):
        self.where = {}
        self.header = {}
        for path in sorted(Path(folder).glob("*.safetensors")):
            with open(path, "rb") as f:
                n = struct.unpack("<Q", f.read(8))[0]
                head = json.loads(f.read(n))
            head.pop("__metadata__", None)
            for name, info in head.items():
                self.where[name] = path
                self.header[name] = (8 + n + info["data_offsets"][0], info["shape"], info["dtype"])
        self.open_files = {}

    def load(self, names):
        out = {}
        for path in sorted({self.where[n] for n in names}):
            if path not in self.open_files:
                self.open_files[path] = mx.load(str(path))
            lazy = self.open_files[path]
            out.update({n: lazy[n] for n in names if self.where[n] == path})
        return out

    def release(self):
        self.open_files = {}
        mx.clear_cache()


class DiskRows(nn.Module):
    """The 20B-parameter n-gram table, read row by row from disk instead of being held in memory."""

    def __init__(self, ckpt, layer_idx):
        super().__init__()
        prefix = f"{PREFIX}layers.{layer_idx}{NGRAM}"
        names = sorted((n for n in ckpt.header if n.startswith(prefix)), key=lambda n: int(n.split("shard_")[1].split(".")[0]))
        if not names:
            raise KeyError("no n-gram shards found under " + prefix)
        self.tables = []
        for name in names:
            offset, shape, dtype = ckpt.header[name]
            if dtype != "BF16":
                raise ValueError(f"expected BF16 n-gram rows, got {dtype}")
            self.tables.append(np.memmap(ckpt.where[name], dtype=np.uint16, mode="r", offset=offset, shape=tuple(shape)))
        self.starts = np.cumsum([0] + [t.shape[0] for t in self.tables])

    def __call__(self, ids):
        mx.eval(ids)
        flat = np.array(ids).reshape(-1)
        if flat.min() < 0 or flat.max() >= self.starts[-1]:
            raise IndexError("n-gram row out of range")
        which = np.searchsorted(self.starts, flat, side="right") - 1
        rows = np.empty((flat.size, self.tables[0].shape[1]), dtype=np.uint16)
        for i in np.unique(which):
            pick = which == i
            rows[pick] = self.tables[i][flat[pick] - self.starts[i]]
        return mx.array(rows).view(mx.bfloat16).reshape(*ids.shape, rows.shape[1])


def fill(module, ckpt, prefix):
    """Load `module` from the checkpoint names under `prefix`, failing loudly if any weight is missing or extra."""
    names = [n for n in ckpt.header if n.startswith(prefix) and NGRAM not in n]
    weights = ckpt.load(names)
    # The table's hashing constants are stored too. The model computes its own; they must be the same numbers.
    for name in [n for n in weights if n.rsplit(".", 1)[-1] in NGRAM_CONSTANTS]:
        owner = module
        for part in name[len(prefix):].split("."):
            owner = getattr(owner, part)
        if owner.tolist() != weights.pop(name).tolist():
            raise ValueError(f"{name}: the checkpoint's constant differs from the model's")
    stem = prefix + "mlp"
    if stem + ".experts.gate_up_proj" in weights:  # experts stacked, gate and up in one tensor
        split_expert_projection(
            weights, stem + ".experts.gate_up_proj", [stem + ".switch_mlp.gate_proj", stem + ".switch_mlp.up_proj"]
        )
        move_expert_projection(weights, stem + ".experts.down_proj", stem + ".switch_mlp.down_proj")
    renamed = []
    for name, value in weights.items():
        short = name[len(prefix):]
        if "conv1d.weight" in short and value.shape[-1] != 1:
            value = value.moveaxis(2, 1)
        renamed.append((short, value))
    # Integer arrays (the n-gram hashing constants) are computed by the model, not stored in the checkpoint.
    wanted = {
        k for k, v in tree_flatten(module.parameters())
        if "ngram_embedding." not in k and not mx.issubdtype(v.dtype, mx.integer)
    }
    got = {k for k, _ in renamed}
    if wanted != got:
        raise KeyError(f"{prefix}: missing {sorted(wanted - got)[:5]} unexpected {sorted(got - wanted)[:5]}")
    module.load_weights(renamed, strict=False)
    mx.eval([v for k, v in tree_flatten(module.parameters()) if "ngram_embedding." not in k])


class Scored(nn.Module):
    """Wraps one MoE block: same output as the block, and adds up the REAP score of each expert."""

    def __init__(self, block):
        super().__init__()
        self.block = block
        self.total = np.zeros(block.num_experts, dtype=np.float64)
        self.count = np.zeros(block.num_experts, dtype=np.int64)

    def __call__(self, x):
        b = self.block
        gates = mx.softmax(b.gate(x), axis=-1, precise=True)
        inds = mx.argpartition(gates, kth=-b.top_k, axis=-1)[..., -b.top_k:]
        scores = mx.take_along_axis(gates, inds, axis=-1)
        if b.norm_topk_prob:
            scores = scores / scores.sum(axis=-1, keepdims=True)
        each = b.switch_mlp(x, inds)
        size = mx.sqrt(mx.sum(mx.square(each.astype(mx.float32)), axis=-1))
        value = size * scores.astype(mx.float32)
        out = (each * scores[..., None]).sum(axis=-2) + b._shared_expert_scale(x) * b.shared_expert(x)
        mx.eval(out, value, inds)
        chosen = np.array(inds).reshape(-1)
        np.add.at(self.total, chosen, np.array(value, dtype=np.float64).reshape(-1))
        np.add.at(self.count, chosen, 1)
        return out

    def reap(self):
        return np.divide(self.total, self.count, out=np.zeros_like(self.total), where=self.count > 0)


def build(folder):
    config = json.loads((Path(folder) / "config.json").read_text())
    text = dict(config.get("text_config", config))
    text["model_type"] = "qwen4_moe_text"
    args = TextConfig.from_dict(text)
    return args, LanguageModel(args)


def run(folder, samples, score=True, keep_logits=False, say=lambda *_: None):
    """Push `samples` (lists of token ids) through the model layer by layer.

    Returns (per-layer expert scores, per-layer counts, last-token logits per sample or None).
    """
    args, lm = build(folder)
    ckpt = Checkpoint(folder)
    model = lm.model
    fill(model.embed_tokens, ckpt, PREFIX + "embed_tokens.")
    ids = [mx.array([s]) for s in samples]
    hidden = [mx.tile(model.embed_tokens(x), (1, 1, args.hc_count)) for x in ids]
    mx.eval(hidden)
    ckpt.release()

    totals, counts = [], []
    for index, layer in enumerate(model.layers):
        began = time.time()
        if "ple" in layer:
            layer.ple.ple_embedding.ngram_embedding = DiskRows(ckpt, index)
        fill(layer, ckpt, f"{PREFIX}layers.{index}.")
        if score:
            layer.mlp = Scored(layer.mlp)
        for i, x in enumerate(ids):
            if layer.is_linear:
                cache, mask = None, _create_qwen3_5_ssm_mask(hidden[i], None)
            else:
                cache = QSAKVCache()  # a fresh one per sample, as the model's own first pass does
                mask = _create_qwen4_exp_attention_mask(hidden[i], cache)
            hidden[i] = layer(hidden[i], x, mask=mask, cache=cache, position_ids=None)
            mx.eval(hidden[i])
        if score:
            totals.append(layer.mlp.reap())
            counts.append(layer.mlp.count.copy())
        model.layers[index] = None  # drop this layer's weights before loading the next
        ckpt.release()
        say(f"layer {index + 1}/{args.num_hidden_layers} {time.time() - began:.0f}s")

    logits = None
    if keep_logits:
        fill(model.hyper_connection_mixer, ckpt, PREFIX + "hyper_connection_mixer.")
        fill(lm.lm_head, ckpt, "lm_head.")
        logits = []
        for h in hidden:
            last = lm.lm_head(model.hyper_connection_mixer(h[:, -1:]))[0, 0]
            mx.eval(last)
            logits.append(last)
    return totals, counts, logits


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("calibration", nargs="?")
    p.add_argument("out", nargs="?")
    p.add_argument("--ask")
    p.add_argument("--max-tokens", type=int, default=1024, help="per sample")
    a = p.parse_args()
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(Path(a.model) / "tokenizer-compat/tokenizer.json"))
    say = lambda line: print(line, flush=True)
    if a.ask:
        _, _, logits = run(a.model, [tok.encode(a.ask).ids], score=False, keep_logits=True, say=say)
        top = mx.argsort(-logits[0].astype(mx.float32))[:5].tolist()
        say("next token, best five: " + repr([tok.decode([t]) for t in top]))
        return
    if not a.calibration or not a.out:
        sys.exit("need CALIBRATION.jsonl and OUT.npz")
    samples = []
    for line in Path(a.calibration).read_text().splitlines():
        ids = tok.encode(json.loads(line)["text"]).ids[: a.max_tokens]
        if len(ids) > 1:
            samples.append(ids)
    say(f"{len(samples)} samples, {sum(map(len, samples))} tokens")
    totals, counts, _ = run(a.model, samples, say=say)
    np.savez(a.out, reap=np.stack(totals), count=np.stack(counts), tokens=sum(map(len, samples)))
    say("saved " + a.out)


if __name__ == "__main__":
    main()
