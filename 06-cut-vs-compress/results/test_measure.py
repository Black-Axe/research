"""A tiny random Qwen4 saved in checkpoint form: the layer-at-a-time path must match the library's normal forward."""
import json
import tempfile
import unittest
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx.utils import tree_flatten, tree_map

import measure

TINY = dict(
    model_type="qwen4_moe_text", hidden_size=32, num_hidden_layers=4, num_attention_heads=4, num_key_value_heads=2,
    head_dim=16, linear_num_value_heads=4, linear_num_key_heads=2, linear_key_head_dim=8, linear_value_head_dim=8,
    linear_conv_kernel_dim=4, num_experts=8, num_experts_per_tok=2, shared_expert_intermediate_size=16,
    moe_intermediate_size=16, rms_norm_eps=1e-6, vocab_size=64, hc_count=4, hc_lowrank=8, ple_layer_ids=[2],
    ple_embed_dim=32, ngram_size=3, heads_per_ngram=8, ngram_vocab_size_base=40, make_ngram_vocab_size_divisible_by=8,
    split_ngram_parts=4, indexer_n_heads=2, indexer_kv_heads=1, indexer_head_dim=8, indexer_budget=64,
    indexer_compress_ratio=4, eos_token_id=0, tie_word_embeddings=False, max_position_embeddings=512,
    rope_parameters=dict(rope_type="default", rope_theta=10000.0, partial_rotary_factor=0.25, mrope_section=[1, 1, 0]),
)


class Measure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mx.random.seed(0)
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name)
        (folder / "config.json").write_text(json.dumps({"text_config": TINY}))
        _, cls.model = measure.build(folder)
        cls.model.update(tree_map(lambda p: p if mx.issubdtype(p.dtype, mx.integer) else p.astype(mx.bfloat16), cls.model.parameters()))
        saved = {}
        for name, value in tree_flatten(cls.model.parameters()):
            constant = name.rsplit(".", 1)[-1] in measure.NGRAM_CONSTANTS  # stored in the real checkpoint too
            if mx.issubdtype(value.dtype, mx.integer) and not constant:
                continue
            if "conv1d.weight" in name and value.shape[-1] != 1:
                value = value.moveaxis(1, 2)
            name = name.replace("ngram_embedding.shards.", "ngram_embedding.shard_")
            out = name if name.startswith("lm_head") else "model.language_model." + name[len("model."):]
            saved[out] = mx.contiguous(value)
        # As the real checkpoint does: all experts stacked, gate and up joined into one tensor.
        for key in [k for k in saved if k.endswith(".switch_mlp.gate_proj.weight")]:
            stem = key.split(".switch_mlp.")[0]
            gate, up, down = (saved.pop(f"{stem}.switch_mlp.{p}.weight") for p in ("gate_proj", "up_proj", "down_proj"))
            saved[stem + ".experts.gate_up_proj"] = mx.contiguous(mx.concatenate([gate, up], axis=-2))
            saved[stem + ".experts.down_proj"] = down
        mx.save_safetensors(str(folder / "model.safetensors"), saved)
        cls.folder = folder
        # the third is long enough to go past the sparse attention's budget (indexer_budget 64, blocks of 4)
        cls.samples = [[1, 5, 9, 2, 7, 3, 3, 8, 11, 4, 6, 10], [12, 0, 13, 14, 15], [1 + (7 * i) % 60 for i in range(150)]]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_same_output_as_the_normal_forward(self):
        _, counts, logits = measure.run(self.folder, self.samples, keep_logits=True)
        for ids, got in zip(self.samples, logits):
            want = self.model(mx.array([ids])).logits[0, -1]
            np.testing.assert_allclose(
                np.array(got.astype(mx.float32)), np.array(want.astype(mx.float32)), rtol=0, atol=1e-5
            )
        tokens = sum(map(len, self.samples))
        for layer in counts:
            self.assertEqual(layer.sum(), tokens * TINY["num_experts_per_tok"])

    def test_score_is_the_mean_over_routed_tokens(self):
        block = self.model.layers[0].mlp
        x = mx.random.normal((1, 6, TINY["hidden_size"])).astype(mx.bfloat16)
        scored = measure.Scored(block)
        np.testing.assert_allclose(
            np.array(scored(x).astype(mx.float32)), np.array(block(x).astype(mx.float32)), rtol=0, atol=1e-5
        )
        gates = np.array(mx.softmax(block.gate(x), axis=-1, precise=True).astype(mx.float32))[0]
        want = np.zeros(TINY["num_experts"])
        seen = np.zeros(TINY["num_experts"])
        for t in range(6):
            chosen = np.argsort(gates[t])[-2:]
            for e in chosen:
                out = block.switch_mlp(x[:, t : t + 1], mx.array([[[int(e)]]]))
                norm = np.linalg.norm(np.array(out.astype(mx.float32)))
                want[e] += norm * gates[t, e] / gates[t, chosen].sum()
                seen[e] += 1
        np.testing.assert_allclose(scored.reap(), want / np.maximum(seen, 1), rtol=0.02)

    def test_missing_weight_is_an_error(self):
        ckpt = measure.Checkpoint(self.folder)
        del ckpt.header["model.language_model.layers.0.mlp.gate.weight"]
        _, lm = measure.build(self.folder)
        with self.assertRaises(KeyError):
            measure.fill(lm.model.layers[0], ckpt, "model.language_model.layers.0.")


if __name__ == "__main__":
    unittest.main()
