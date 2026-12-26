#!/usr/bin/env python3
"""`view.py MODEL VIEW`: a folder that links the weights and copies only data files, with no Python code.

The converter then has nothing from the download it could run. The tokenizer comes from tokenizer-compat/."""
import json, shutil, sys
from pathlib import Path

model, view = Path(sys.argv[1]), Path(sys.argv[2])
view.mkdir(parents=True)
for f in model.glob("*.safetensors"):
    (view / f.name).symlink_to(f.resolve())
# the download's preprocessor and config files, then the compatible tokenizer on top
for f in [*model.iterdir(), *Path(sys.argv[3] if len(sys.argv) > 3 else model / "tokenizer-compat").iterdir()]:
    if f.suffix in (".json", ".jinja", ".txt") and f.is_file():
        if f.suffix == ".json":
            data = json.loads(f.read_text())
            if isinstance(data, dict):
                data.pop("auto_map", None)
                if data.get("tokenizer_class") == "TokenizersBackend":  # a transformers 5 name; the converter has 4
                    data["tokenizer_class"] = "PreTrainedTokenizerFast"
                    if isinstance(data.get("extra_special_tokens"), list):
                        data["additional_special_tokens"] = data.pop("extra_special_tokens")
            (view / f.name).write_text(json.dumps(data))
        else:
            shutil.copy(f, view / f.name)
