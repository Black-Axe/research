import json, tempfile, unittest
from pathlib import Path
import mlx.core as mx
import numpy as np
from cut import cut, kept


class CutTest(unittest.TestCase):
    def test_pooled_by_use(self):
        a = {"reap": np.array([[9.0, 1.0, 2.0]]), "count": np.array([[1, 10, 10]])}
        b = {"reap": np.array([[0.0, 1.0, 2.0]]), "count": np.array([[9, 10, 10]])}
        self.assertEqual(kept([a, b], 2)[0].tolist(), [1, 2])  # expert 0 pools to 0.9

    def test_slices_only_expert_rows(self):
        with tempfile.TemporaryDirectory() as t:
            src, out = Path(t) / "m", Path(t) / "o"
            src.mkdir()
            (src / "config.json").write_text(json.dumps({"text_config": {"num_experts": 4, "num_hidden_layers": 2}}))
            w = {}
            for i in range(2):
                p = f"model.language_model.layers.{i}.mlp."
                for n, shape in (("experts.gate_up_proj", (4, 6, 3)), ("experts.down_proj", (4, 3, 5)), ("gate.weight", (4, 3))):
                    w[p + n] = mx.arange(int(np.prod(shape))).reshape(shape)
            w["model.language_model.layers.0.self_attn.q_norm.weight"] = mx.arange(4)
            mx.save_safetensors(str(src / "model-00001.safetensors"), w)
            z = {"reap": np.array([[4.0, 1, 3, 2], [1.0, 4, 2, 3]]), "count": np.ones((2, 4))}
            cut(src, out, 2, [z])
            got = mx.load(str(out / "model-00001.safetensors"))
            for i, rows in enumerate(([0, 2], [1, 3])):
                for name in w:
                    if f"layers.{i}.mlp" in name:
                        self.assertTrue(mx.array_equal(got[name], w[name][mx.array(rows)]).item(), name)
            self.assertTrue(mx.array_equal(got["model.language_model.layers.0.self_attn.q_norm.weight"], mx.arange(4)).item())
            self.assertEqual(json.loads((out / "config.json").read_text())["text_config"]["num_experts"], 2)


if __name__ == "__main__":
    unittest.main()
