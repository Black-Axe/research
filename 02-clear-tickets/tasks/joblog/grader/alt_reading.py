# Alternative reading of variant A (ids in file order, not start-time order).
# selfcheck.py checks that this fails exactly the clarified checks in task.json.
import json, os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
def _parse(path):
    if not os.path.exists(path): return [], None
    with open(path, "rb") as f: raw = f.read()
    ev, off, rows = [], 0, []
    for n, l in enumerate(raw.split(b"\n"), 1):
        if l.strip(): rows.append((n, off, l))
        off += len(l) + 1
    for i, (n, o, l) in enumerate(rows):
        try: ev.append(json.loads(l))
        except ValueError:
            if i == len(rows) - 1: return ev, o
            raise ValueError(f"broken line {n}")
    return ev, None
def load_events(path): return _parse(path)[0]
def append_event(path, event):
    _, cut = _parse(path)
    if cut is not None: os.truncate(path, cut)
    pre = b""
    if os.path.exists(path) and os.path.getsize(path):
        with open(path, "rb") as f:
            f.seek(-1, 2); pre = b"" if f.read() == b"\n" else b"\n"
    with open(path, "ab") as f: f.write(pre + json.dumps(event).encode() + b"\n")
def _starts(path): return sorted((e for e in load_events(path) if e["status"] == "started"), key=lambda e: datetime.fromisoformat(e["at"]))
def jobs_on(path, day): return [e["id"] for e in load_events(path) if e["status"] == "started" if datetime.fromisoformat(e["at"]).astimezone(NY).date() == day]
def can_start(path, job_type, now, caps, max_minutes=30):
    if job_type not in caps: return False, f"unknown job type: {job_type}"
    ev, st = load_events(path), _starts(path); fin = {e["id"] for e in ev if e["status"] != "started"}
    for e in st:
        if e["id"] not in fin and now - datetime.fromisoformat(e["at"]) < timedelta(minutes=max_minutes): return False, f"busy: {e['id']}"
    used = sum(e["type"] == job_type and datetime.fromisoformat(e["at"]).astimezone(NY).date() == now.astimezone(NY).date() for e in st)
    return (False, f"daily cap reached: {job_type} {used}/{caps[job_type]}") if used >= caps[job_type] else (True, "ok")
