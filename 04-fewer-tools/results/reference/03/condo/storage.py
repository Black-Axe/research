import json
from datetime import date
from pathlib import Path
from .ledger import Ledger
def save(path, ledger):
    Path(path).write_text(json.dumps({"deposits": [{"date": d.date.isoformat(), "cents": d.cents, "note": d.note} for d in ledger.deposits()]}))
def load(path):
    ledger = Ledger()
    if not Path(path).exists(): return ledger
    try:
        for d in json.loads(Path(path).read_text())["deposits"]:
            ledger.add(date.fromisoformat(d["date"]), d["cents"], d.get("note", ""))
    except (KeyError, TypeError, AttributeError) as e: raise ValueError(f"bad data file: {e}")
    return ledger
