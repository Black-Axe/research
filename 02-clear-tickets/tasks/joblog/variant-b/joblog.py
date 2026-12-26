"""Append-only log of AI worker jobs, one JSON object per line."""
import json
from datetime import datetime


def load_events(path):
    events = []
    with open(path) as f:
        for line in f:
            events.append(json.loads(line))
    return events


def append_event(path, event):
    with open(path, "a") as f:
        f.write(json.dumps(event) + "\n")


def jobs_on(path, day):
    """Ids of jobs started on `day` (a date), in the order they started."""
    return [e["id"] for e in load_events(path)
            if e["status"] == "started" and datetime.fromisoformat(e["at"]).date() == day]
