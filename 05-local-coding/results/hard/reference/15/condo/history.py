import json
from pathlib import Path
def snapshot(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {"deposits": []}
def remember(path, before):
    after = snapshot(path)
    history = before.pop("history", [])
    skip = ("history", "next_id")
    ids = lambda s: [{k: v for k, v in d.items() if k != "id"} for d in s.get("deposits", [])]
    same = ids(after) == ids(before) and len(after["deposits"]) == len(before["deposits"]) and after.get("goal") == before.get("goal")
    if not same:
        after["history"] = history + [before]
        Path(path).write_text(json.dumps(after))
def undo(path):
    now = snapshot(path)
    history = now.get("history", [])
    if not history: raise ValueError("nothing to undo")
    state = history.pop()
    state["history"] = history
    state["next_id"] = now.get("next_id", 1)
    Path(path).write_text(json.dumps(state))
