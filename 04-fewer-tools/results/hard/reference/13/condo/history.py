import json
from pathlib import Path
def snapshot(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {"deposits": []}
def remember(path, before):
    after = snapshot(path)
    history = before.pop("history", [])
    now = {k: v for k, v in after.items() if k != "history"}
    if now != before:
        after["history"] = history + [before]
        Path(path).write_text(json.dumps(after))
def undo(path):
    history = snapshot(path).get("history", [])
    if not history: raise ValueError("nothing to undo")
    state = history.pop()
    state["history"] = history
    Path(path).write_text(json.dumps(state))
