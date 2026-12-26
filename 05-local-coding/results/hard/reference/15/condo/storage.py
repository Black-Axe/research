import json
from datetime import date
from pathlib import Path
from .goal import Goal
from .ledger import Ledger
def _read(path):
    if not Path(path).exists(): return {"deposits": []}
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict): raise ValueError("bad data file")
    return data
def save(path, ledger):
    data = _read(path)
    data["deposits"] = [{"date": d.date.isoformat(), "cents": d.cents, "note": d.note, "id": d.id} for d in ledger.deposits()]
    data["next_id"] = max(ledger.next_id, data.get("next_id", 1))
    Path(path).write_text(json.dumps(data))
def load(path):
    ledger = Ledger()
    try:
        data = _read(path)
        for d in data["deposits"]: ledger.restore(date.fromisoformat(d["date"]), d["cents"], d.get("note", ""), d.get("id"))
        ledger.next_id = max(ledger.next_id, data.get("next_id", 1))
    except (KeyError, TypeError, AttributeError) as e: raise ValueError(f"bad data file: {e}")
    if any(not d.cents or ledger.total(d.date) < 0 for d in ledger.deposits()): raise ValueError("bad data file: amounts")
    return ledger
def save_goal(path, goal):
    data = _read(path)
    data["goal"] = [goal.target_cents, goal.target_date.isoformat(), goal.start_date.isoformat(), goal.start_cents]
    Path(path).write_text(json.dumps(data))
def load_goal(path):
    g = _read(path).get("goal")
    return None if g is None else Goal(g[0], date.fromisoformat(g[1]), date.fromisoformat(g[2]), g[3])
