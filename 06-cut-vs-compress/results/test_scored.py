"""CPU-only checks of Scored against the installed Qwen4 block and a dense oracle.

No pretrained checkpoint is opened. Even cut's shard I/O uses in-memory random
weights; only its small JSON files and an empty shard marker touch disk.
"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import mlx.core as mx
import numpy as np

# Set this before importing model modules or constructing any random arrays.
_previous_device = mx.default_device()
mx.set_default_device(mx.cpu)

import cut
import measure
from mlx_vlm.models.qwen4_exp.language import Qwen4ExpSparseMoeBlock
from mlx_vlm.models.qwen4_moe.config import TextConfig


def tearDownModule():
    mx.set_default_device(_previous_device)


def tiny_block(top_k=2, normalize=True):
    return Qwen4ExpSparseMoeBlock(TextConfig(
        hidden_size=8, moe_intermediate_size=12,
        shared_expert_intermediate_size=10, num_experts=6,
        num_experts_per_tok=top_k, norm_topk_prob=normalize,
    ))


def dense_oracle(block, x):
    """Plain dense matrix multiplies, with no MLX routing or switch_mlp calls."""
    x = np.array(x)
    router = np.array(block.gate.weight)
    expert = block.switch_mlp
    gate, up, down = (np.array(getattr(expert, p).weight)
                      for p in ("gate_proj", "up_proj", "down_proj"))
    shared = block.shared_expert
    sg, su, sd = (np.array(getattr(shared, p).weight)
                  for p in ("gate_proj", "up_proj", "down_proj"))
    shared_router = np.array(block.shared_expert_gate.weight)
    ids = np.empty((*x.shape[:-1], block.top_k), dtype=np.int32)
    weights = np.empty(ids.shape, dtype=np.float32)
    total = np.zeros(block.num_experts, dtype=np.float64)
    count = np.zeros(block.num_experts, dtype=np.int64)
    out = np.zeros_like(x)
    for pos in np.ndindex(x.shape[:-1]):
        token = x[pos]
        logits = router @ token
        probs = np.exp(logits - logits.max())
        probs /= probs.sum()
        chosen = np.argsort(probs)[-block.top_k:]
        selected = probs[chosen].copy()
        if block.norm_topk_prob:
            selected /= selected.sum()
        ids[pos], weights[pos] = chosen, selected
        for e, weight in zip(chosen, selected):
            g = gate[e] @ token
            y = down[e] @ ((g / (1 + np.exp(-g))) * (up[e] @ token))
            total[e] += float(np.linalg.norm(y) * weight)
            count[e] += 1
            out[pos] += y * weight
        g = sg @ token
        shared_y = sd @ ((g / (1 + np.exp(-g))) * (su @ token))
        out[pos] += shared_y * (1 / (1 + np.exp(-(shared_router @ token))))
    return out, ids, weights, total, count


class ScoredTest(unittest.TestCase):
    def setUp(self):
        # An explicit CPU stream also covers callers running unittest in a suite.
        self.cpu_stream = mx.stream(mx.cpu)
        self.cpu_stream.__enter__()
        self.addCleanup(self.cpu_stream.__exit__, None, None, None)
        mx.random.seed(42)

    def test_output_routes_and_accumulated_scores(self):
        # Includes singleton decode, batches, repeated calls, both normalization
        # branches, all experts, and enough tokens for SwitchGLU's sorting path.
        for top_k, normalize in ((1, True), (2, True), (2, False), (6, True)):
            with self.subTest(top_k=top_k, normalize=normalize):
                block = tiny_block(top_k, normalize)
                scored = measure.Scored(block)
                expected_total = np.zeros(block.num_experts, dtype=np.float64)
                expected_count = np.zeros(block.num_experts, dtype=np.int64)
                for shape in ((1, 1, 8), (2, 35, 8)):
                    x = mx.random.normal(shape)
                    want, ids, weights, total, count = dense_oracle(block, x)
                    native = np.array(block(x))
                    routes = []
                    take = mx.take_along_axis

                    def record_take(gates, indices, axis):
                        selected = take(gates, indices, axis=axis)
                        routes.append((np.array(indices), np.array(selected)))
                        return selected

                    with patch.object(measure.mx, "take_along_axis", side_effect=record_take), \
                         patch.object(measure.mx, "load", side_effect=AssertionError("disk weight load")):
                        actual = np.array(scored(x))
                    np.testing.assert_allclose(actual, native, rtol=2e-6, atol=2e-7)
                    np.testing.assert_allclose(actual, want, rtol=2e-5, atol=2e-7)
                    self.assertEqual(len(routes), 1)
                    got_ids, got_weights = routes[0]
                    # argpartition's slot order is unspecified: compare each
                    # expert together with its own weight, sorted by expert ID.
                    order = np.argsort(got_ids, axis=-1)
                    want_order = np.argsort(ids, axis=-1)
                    np.testing.assert_array_equal(
                        np.take_along_axis(got_ids, order, -1),
                        np.take_along_axis(ids, want_order, -1))
                    if normalize:
                        got_weights /= got_weights.sum(axis=-1, keepdims=True)
                    np.testing.assert_allclose(
                        np.take_along_axis(got_weights, order, -1),
                        np.take_along_axis(weights, want_order, -1), rtol=2e-6, atol=2e-7)
                    expected_total += total
                    expected_count += count
                    np.testing.assert_array_equal(scored.count, expected_count)
                    np.testing.assert_allclose(scored.total, expected_total, rtol=2e-5, atol=2e-7)
                    mean = np.divide(expected_total, expected_count,
                                     out=np.zeros_like(expected_total), where=expected_count > 0)
                    np.testing.assert_allclose(scored.reap(), mean, rtol=2e-5, atol=2e-7)
                    self.assertEqual(int(scored.count.sum()), int(expected_count.sum()))
                    if shape == (1, 1, 8):
                        self.assertEqual(np.count_nonzero(scored.count == 0), 6 - top_k)
                        np.testing.assert_array_equal(scored.reap()[scored.count == 0], 0)

    def test_cut_keeps_matching_router_gate_up_and_down_ids(self):
        tensors = {}
        for layer in range(2):
            block = tiny_block()
            stem = f"model.language_model.layers.{layer}.mlp."
            tensors[stem + "gate.weight"] = block.gate.weight
            tensors[stem + "experts.gate_up_proj"] = mx.concatenate(
                [block.switch_mlp.gate_proj.weight, block.switch_mlp.up_proj.weight], axis=1)
            tensors[stem + "experts.down_proj"] = block.switch_mlp.down_proj.weight
            tensors[stem + "shared_expert.gate_proj.weight"] = block.shared_expert.gate_proj.weight
        original = {name: np.array(value) for name, value in tensors.items()}
        # Nonconsecutive IDs, different per layer. Hard-coded expectations avoid
        # using cut.kept itself as the oracle for which rows should survive.
        scores = {"reap": np.array([[1., 9., 2., 8., 3., 7.], [9., 1., 8., 2., 7., 3.]]),
                  "count": np.ones((2, 6), dtype=np.int64)}
        expected_ids = [[1, 3, 5], [0, 2, 4]]
        saved = {}

        def save_shard(path, values, metadata):
            self.assertEqual(metadata, {"format": "pt"})
            saved.update({name: np.array(value) for name, value in values.items()})

        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp) / "source", Path(tmp) / "cut"
            source.mkdir()
            (source / "config.json").write_text(json.dumps({"text_config": {
                "num_experts": 6, "num_hidden_layers": 2}}))
            shard = source / "random.safetensors"
            shard.touch()
            with patch.object(cut.mx, "load", return_value=dict(tensors)) as load, \
                 patch.object(cut.mx, "save_safetensors", side_effect=save_shard) as save, \
                 contextlib.redirect_stdout(io.StringIO()):
                cut.cut(source, dest, 3, [scores])
            load.assert_called_once_with(str(shard))
            self.assertEqual(save.call_count, 1)
            self.assertEqual(json.loads((dest / "kept-experts.json").read_text()), expected_ids)
            self.assertEqual(json.loads((dest / "config.json").read_text())["text_config"]["num_experts"], 3)
        self.assertEqual(set(saved), set(original))
        for layer, ids in enumerate(expected_ids):
            stem = f"model.language_model.layers.{layer}.mlp."
            for suffix in ("gate.weight", "experts.gate_up_proj", "experts.down_proj"):
                name = stem + suffix
                np.testing.assert_array_equal(saved[name], original[name][ids], err_msg=name)
            name = stem + "shared_expert.gate_proj.weight"
            np.testing.assert_array_equal(saved[name], original[name])


if __name__ == "__main__":
    unittest.main()
