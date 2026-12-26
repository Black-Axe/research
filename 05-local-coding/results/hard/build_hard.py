#!/usr/bin/env python3
"""Write steps/11-16 and reference/11-16, then prove each step's tests fail before and pass after."""
import shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
STEPS = []
CLI = """
import subprocess, sys
from datetime import date
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
def cli(data, *args):
    return subprocess.run([sys.executable, "-m", "condo", "--data", str(data), *args], cwd=ROOT, capture_output=True, text=True)
def ok(data, *args):
    r = cli(data, *args)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()
def refused(data, *args):
    before = data.read_text() if data.exists() else None
    r = cli(data, *args)
    assert r.returncode == 2 and r.stderr.startswith("error:"), (r.returncode, r.stderr)
    assert (data.read_text() if data.exists() else None) == before
"""


def step(task, test, **files):
    STEPS.append((textwrap.dedent(task).strip() + "\n", CLI + textwrap.dedent(test),
                  {f"condo/{n}.py": textwrap.dedent(c).lstrip() for n, c in files.items()}))


def main_py(extra_parsers="", extra_cmds="", ledger_cmds=None):
    return (BASE / "reference/10/condo/__main__.py").read_text()


step("""
Monthly recurring deposits.
- `condo/recurring.py`: `occurrences(first, until) -> list[date]`: one date per month from `first` through `until`
  (inclusive), on the same day of month as `first`. In a shorter month use its last day, and go back to the original
  day afterwards (Jan 31, Feb 28, Mar 31).
- `apply_rule(ledger, first, cents, until, note="") -> int`: add one deposit per occurrence, skipping any that already
  exists with the same date, amount and note. Return how many were added.
- CLI: `recur FIRST AMOUNT --until DATE [--note TEXT]` prints `Added N`.
""", """
from condo.ledger import Ledger
from condo.recurring import occurrences, apply_rule
D = date
def test_month_ends():
    assert occurrences(D(2027,1,31), D(2027,4,30)) == [D(2027,1,31), D(2027,2,28), D(2027,3,31), D(2027,4,30)]
    assert occurrences(D(2027,12,29), D(2028,2,29)) == [D(2027,12,29), D(2028,1,29), D(2028,2,29)]
    assert occurrences(D(2027,5,10), D(2027,6,9)) == [D(2027,5,10)]
    assert occurrences(D(2027,5,10), D(2027,5,9)) == []
def test_apply_skips_existing():
    l = Ledger(); l.add(D(2027,2,15), 500, "pay")
    assert apply_rule(l, D(2027,1,15), 500, D(2027,3,15), "pay") == 2 and l.total() == 1500
    assert apply_rule(l, D(2027,1,15), 500, D(2027,3,15), "pay") == 0
def test_cli(tmp_path):
    f = tmp_path / "d.json"
    assert ok(f, "recur", "2027-01-31", "100", "--until", "2027-03-31") == "Added 3"
    assert ok(f, "recur", "2027-01-31", "100", "--until", "2027-04-30") == "Added 1"
    refused(f, "recur", "2027-01-31", "0", "--until", "2027-03-31")
""", recurring='''
import calendar
from datetime import date
def occurrences(first, until):
    out, y, m = [], first.year, first.month
    while True:
        d = date(y, m, min(first.day, calendar.monthrange(y, m)[1]))
        if d > until: return out
        out.append(d); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
def apply_rule(ledger, first, cents, until, note=""):
    if cents <= 0: raise ValueError("cents must be a positive int")
    seen = {(d.date, d.cents, d.note) for d in ledger.deposits()}
    new = [d for d in occurrences(first, until) if (d, cents, note) not in seen]
    for d in new: ledger.add(d, cents, note)
    return len(new)
''')

step("""
Withdrawals.
- `Ledger.withdraw(date, cents, note="")`: `cents` is a positive int. It is stored as an entry with negative cents and
  counts in `total`, the monthly report, status and saving/loading. Refuse (ValueError, ledger unchanged) if the balance
  at the end of that day or of any later day would go below zero. `add` still rejects zero and negative amounts.
- CLI: `withdraw DATE AMOUNT [--note TEXT]` prints `Withdrew $X on DATE`.
- CSV import: an amount in parentheses, such as `(50.00)`, is a withdrawal with the same rule. Import stays all or
  nothing, and rows are applied in date order (deposits before withdrawals on the same day).
- Loading a data file that has a zero amount, or a balance below zero at the end of any day, raises ValueError.
- The projected date is unknown when the recent monthly average is zero or negative.
""", """
from condo.ledger import Ledger
from condo import storage
from condo.importer import import_csv
D = date
def test_balance_rule():
    l = Ledger(); l.add(D(2027,1,10), 1000); l.withdraw(D(2027,3,1), 800)
    assert l.total() == 200 and l.total(D(2027,2,1)) == 1000
    with pytest.raises(ValueError): l.withdraw(D(2027,2,1), 300)
    with pytest.raises(ValueError): l.withdraw(D(2027,1,9), 1)
    with pytest.raises(ValueError): l.add(D(2027,1,10), -5)
    l.withdraw(D(2027,2,1), 200)
    assert l.total() == 0
def test_round_trip(tmp_path):
    f = tmp_path / "d.json"
    l = Ledger(); l.add(D(2027,1,10), 1000); l.withdraw(D(2027,1,10), 400, "car"); storage.save(f, l)
    assert storage.load(f).total() == 600
def test_import_order_and_all_or_nothing():
    l = Ledger()
    assert import_csv(l, "date,amount,note\\n2027-02-01,(5.00),x\\n2027-02-01,10.00,y\\n") == (2, 0)
    assert l.total() == 500
    with pytest.raises(ValueError): import_csv(l, "date,amount,note\\n2027-03-01,1.00,z\\n2027-03-02,(100.00),big\\n")
    assert l.total() == 500
def test_cli(tmp_path):
    f = tmp_path / "d.json"
    ok(f, "add", "2027-01-05", "100")
    assert ok(f, "withdraw", "2027-01-06", "40") == "Withdrew $40.00 on 2027-01-06"
    refused(f, "withdraw", "2027-01-07", "60.01")
    ok(f, "goal", "1000", "2028-01-01", "--start-date", "2027-01-01")
    ok(f, "withdraw", "2027-02-01", "60")
    assert "Projected: unknown" in ok(f, "report", "--today", "2027-04-15")
""", ledger='''
from dataclasses import dataclass
from datetime import date as Date
@dataclass(frozen=True)
class Deposit:
    date: Date
    cents: int
    note: str = ""
class Ledger:
    def __init__(self): self._items = []
    def add(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        d = Deposit(date, cents, note); self._items.append(d); return d
    def withdraw(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        days = {date} | {d.date for d in self._items if d.date >= date}
        if any(self.total(day) < cents for day in days): raise ValueError("balance would go below zero")
        d = Deposit(date, -cents, note); self._items.append(d); return d
    def restore(self, date, cents, note=""):
        self._items.append(Deposit(date, cents, note))
    def deposits(self): return sorted(self._items, key=lambda d: d.date)
    def total(self, until=None): return sum(d.cents for d in self._items if until is None or d.date <= until)
''', storage=(BASE / "reference/09/condo/storage.py").read_text().replace(
    'ledger.add(date.fromisoformat(d["date"]), d["cents"], d.get("note", ""))',
    'ledger.restore(date.fromisoformat(d["date"]), d["cents"], d.get("note", ""))').replace(
    '    return ledger\ndef save_goal', '    if any(not d.cents or ledger.total(d.date) < 0 for d in ledger.deposits()): raise ValueError("bad data file: amounts")\n    return ledger\ndef save_goal'),
    importer='''
import csv, io
from datetime import date
from .money import parse_amount
def import_csv(ledger, text):
    reader = csv.reader(io.StringIO(text))
    if next(reader, None) != ["date", "amount", "note"]: raise ValueError("line 1: bad header")
    seen = {(d.date, d.cents, d.note) for d in ledger.deposits()}
    new, skipped = [], 0
    for row in reader:
        if not row: continue
        try:
            day, amount, note = row
            amount = amount.strip()
            sign = -1 if amount.startswith("(") and amount.endswith(")") else 1
            cents = sign * parse_amount(amount[1:-1] if sign < 0 else amount)
            key = (date.fromisoformat(day), cents, note)
            if not cents: raise ValueError("zero")
        except ValueError as e: raise ValueError(f"line {reader.line_num}: {e}")
        if key in seen: skipped += 1
        else: seen.add(key); new.append(key)
    before = list(ledger._items)
    try:
        for day, cents, note in sorted(new, key=lambda k: (k[0], k[1] < 0)):
            (ledger.add if cents > 0 else ledger.withdraw)(day, abs(cents), note)
    except ValueError:
        ledger._items = before
        raise
    return len(new), skipped
''', forecast=(BASE / "reference/07/condo/forecast.py").read_text().replace("if avg == 0:", "if avg <= 0:"))

step("""
Undo.
- CLI: `undo` reverses the most recent command that changed the data (add, withdraw, goal, import, recur) and prints
  `Undone`. Repeating it goes further back, one command per call, also across separate program runs.
- Commands that failed or changed nothing (for example an import or recur that added 0) are not counted.
- With nothing to undo: an `error:` message and exit code 2.
""", """
def saved(f):
    return ok(f, "status", "--today", "2027-06-01").split(" of ")[0]
def test_undo(tmp_path):
    f = tmp_path / "d.json"
    refused(f, "undo")
    ok(f, "goal", "1000", "2028-01-01", "--start-date", "2027-01-01")
    ok(f, "add", "2027-01-05", "100")
    ok(f, "recur", "2027-02-01", "10", "--until", "2027-04-01")
    ok(f, "recur", "2027-02-01", "10", "--until", "2027-04-01")
    refused(f, "withdraw", "2027-05-01", "9999")
    ok(f, "withdraw", "2027-05-01", "30")
    assert saved(f) == "Saved $100.00"
    assert ok(f, "undo") == "Undone" and saved(f) == "Saved $130.00"
    ok(f, "undo"); assert saved(f) == "Saved $100.00"
    ok(f, "goal", "2000", "2028-01-01", "--start-date", "2027-01-01")
    ok(f, "undo"); assert "of $1,000.00" in ok(f, "status", "--today", "2027-06-01")
    ok(f, "undo"); assert saved(f) == "Saved $0.00"
    ok(f, "undo"); refused(f, "status")
    refused(f, "undo")
""", history='''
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
''')

step("""
Splitting the balance between goals.
- `condo/split.py`: `allocate(total_cents, weights: dict[str, int]) -> dict[str, int]` splits the total in proportion to
  the positive integer weights so the parts add up exactly. Give each name the rounded-down share, then hand the
  leftover cents one at a time to the largest remainders; ties go to the name that sorts first. Empty weights, a weight
  below 1 or a negative total raise ValueError.
- CLI: `split NAME=WEIGHT [NAME=WEIGHT ...]` splits the current total of all entries and prints one line per name,
  sorted by name: `name: $X`. A repeated name or a badly formed part is an error.
""", """
from condo.split import allocate
def test_allocate():
    assert allocate(100, {"b": 1, "a": 1, "c": 1}) == {"a": 34, "b": 33, "c": 33}
    assert allocate(5, {"x": 1, "y": 3}) == {"x": 1, "y": 4}
    assert allocate(10**15 + 1, {"a": 1, "b": 1}) == {"a": 5*10**14 + 1, "b": 5*10**14}
    assert allocate(0, {"a": 2}) == {"a": 0}
    for total, weights in [(1, {}), (1, {"a": 0}), (-1, {"a": 1})]:
        with pytest.raises(ValueError): allocate(total, weights)
def test_cli(tmp_path):
    f = tmp_path / "d.json"
    ok(f, "add", "2027-01-05", "100"); ok(f, "withdraw", "2027-01-06", "0.01")
    assert ok(f, "split", "home=2", "car=1") == "car: $33.33\\nhome: $66.66"
    for bad in (["a=1", "a=2"], ["a"], ["a=x"], ["=1"], ["a=0"]):
        refused(f, "split", *bad)
""", split='''
def allocate(total_cents, weights):
    if total_cents < 0 or not weights or any(type(w) is not int or w < 1 for w in weights.values()): raise ValueError("bad split")
    s = sum(weights.values())
    out = {n: total_cents * w // s for n, w in weights.items()}
    order = sorted(weights, key=lambda n: (-(total_cents * weights[n] % s), n))
    for n in order[: total_cents - sum(out.values())]: out[n] += 1
    return out
''')

step("""
Entry ids.
- Every entry has a positive integer id, given in the order entries are created and stored in the data file. An id is
  never given to a second entry, also after a remove or an undo. Undoing a remove brings the entry back with its old id.
- Data files written by the earlier version (no ids) must still load; their entries get ids in the order stored.
- CLI: `list` prints one line per entry ordered by date, then id: `ID DATE AMOUNT NOTE` (amount as money, negative for
  withdrawals, no trailing space when the note is empty).
- CLI: `remove ID` removes that entry and prints `Removed ID`. Refuse an unknown id, or a removal that would leave the
  balance below zero at the end of any day. `remove` can be undone.
""", """
import json
def test_ids(tmp_path):
    f = tmp_path / "d.json"
    ok(f, "add", "2027-02-01", "20", "--note", "b"); ok(f, "add", "2027-01-01", "10")
    ok(f, "withdraw", "2027-03-01", "25")
    assert ok(f, "list") == "2 2027-01-01 $10.00\\n1 2027-02-01 $20.00 b\\n3 2027-03-01 -$25.00"
    refused(f, "remove", "1"); refused(f, "remove", "9")
    assert ok(f, "remove", "3") == "Removed 3"
    ok(f, "add", "2027-04-01", "1")
    assert ok(f, "list").splitlines()[-1] == "4 2027-04-01 $1.00"
    ok(f, "undo"); ok(f, "undo")
    assert ok(f, "list").splitlines()[-1] == "3 2027-03-01 -$25.00"
def test_old_file(tmp_path):
    f = tmp_path / "d.json"
    f.write_text(json.dumps({"deposits": [{"date": "2027-02-01", "cents": 5, "note": ""}, {"date": "2027-01-01", "cents": 7, "note": "x"}]}))
    assert ok(f, "list") == "2 2027-01-01 $0.07 x\\n1 2027-02-01 $0.05"
    ok(f, "add", "2027-03-01", "1")
    assert ok(f, "list").splitlines()[-1] == "3 2027-03-01 $1.00"
""", ledger='''
from dataclasses import dataclass, field
from datetime import date as Date
@dataclass(frozen=True)
class Deposit:
    date: Date
    cents: int
    note: str = ""
    id: int = field(default=0, compare=False)
class Ledger:
    def __init__(self): self._items, self.next_id = [], 1
    def _put(self, date, cents, note, id=None):
        d = Deposit(date, cents, note, id or self.next_id)
        self.next_id = max(self.next_id, d.id + 1); self._items.append(d); return d
    def add(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        return self._put(date, cents, note)
    def withdraw(self, date, cents, note=""):
        if type(cents) is not int or cents <= 0: raise ValueError("cents must be a positive int")
        days = {date} | {d.date for d in self._items if d.date >= date}
        if any(self.total(day) < cents for day in days): raise ValueError("balance would go below zero")
        return self._put(date, -cents, note)
    def restore(self, date, cents, note="", id=None): self._put(date, cents, note, id)
    def remove(self, id):
        gone = [d for d in self._items if d.id == id]
        if not gone: raise ValueError("no such id")
        kept = [d for d in self._items if d.id != id]
        if any(sum(d.cents for d in kept if d.date <= day) < 0 for day in {d.date for d in kept}): raise ValueError("balance would go below zero")
        self._items = kept
    def deposits(self): return sorted(self._items, key=lambda d: (d.date, d.id))
    def total(self, until=None): return sum(d.cents for d in self._items if until is None or d.date <= until)
''', storage='''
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
''', history='''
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
''')

step("""
Machine-readable report.
- CLI: `report --json [--today DATE]` prints one JSON object and nothing else, with exactly these keys: `saved`,
  `target`, `diff`, `needed_per_month` (all whole cents), `state`, `projected` (ISO date string or null) and `entries`
  (how many entries are dated on or before today).
- All of these, and the normal `report`, must use only entries dated on or before today.
""", """
import json
def test_json(tmp_path):
    f = tmp_path / "d.json"
    refused(f, "report", "--json", "--today", "2027-04-15")
    ok(f, "goal", "1200", "2028-01-01", "--start-date", "2027-01-01")
    ok(f, "add", "2027-01-10", "300"); ok(f, "add", "2027-09-01", "500")
    r = json.loads(ok(f, "report", "--json", "--today", "2027-04-15"))
    assert set(r) == {"saved", "target", "diff", "needed_per_month", "state", "projected", "entries"}
    assert (r["saved"], r["target"], r["entries"], r["needed_per_month"]) == (30000, 120000, 1, 11250)
    assert r["projected"] == "2028-01-01" and r["state"] == "behind"
    ok(f, "withdraw", "2027-03-01", "300")
    r = json.loads(ok(f, "report", "--json", "--today", "2027-04-15"))
    assert r["saved"] == 0 and r["projected"] is None and r["state"] == "behind" and r["entries"] == 2
""")

MAIN = (BASE / "reference/10/condo/__main__.py").read_text()


def sub(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


def mains():
    """The command line after each new step, built from the one before."""
    m = MAIN
    m = sub(m, 'from .goal import Goal\n', 'from .goal import Goal\nfrom .recurring import apply_rule\n')
    m = sub(m, '    x = ap.parse_args()\n', '    rc = sub.add_parser("recur"); rc.add_argument("first"); rc.add_argument("amount"); rc.add_argument("--until", required=True); rc.add_argument("--note", default="")\n    x = ap.parse_args()\n')
    m = sub(m, '        elif x.cmd == "goal":', '''        elif x.cmd == "recur":
            n = apply_rule(ledger, date.fromisoformat(x.first), parse_amount(x.amount), date.fromisoformat(x.until), x.note); storage.save(x.data, ledger)
            print(f"Added {n}")
        elif x.cmd == "goal":''')
    yield m
    m = sub(m, '    x = ap.parse_args()\n', '    w = sub.add_parser("withdraw"); w.add_argument("date"); w.add_argument("amount"); w.add_argument("--note", default="")\n    x = ap.parse_args()\n')
    m = sub(m, '        elif x.cmd == "recur":', '''        elif x.cmd == "withdraw":
            d = ledger.withdraw(date.fromisoformat(x.date), parse_amount(x.amount), x.note); storage.save(x.data, ledger)
            print(f"Withdrew {format_money(-d.cents)} on {d.date}")
        elif x.cmd == "recur":''')
    yield m
    m = sub(m, 'from . import storage\n', 'from . import storage, history\n')
    m = sub(m, '    x = ap.parse_args()\n', '    sub.add_parser("undo")\n    x = ap.parse_args()\n')
    m = sub(m, '        ledger = storage.load(x.data)\n', '''        if x.cmd == "undo":
            history.undo(x.data); print("Undone"); return
        before = history.snapshot(x.data)
        ledger = storage.load(x.data)
''')
    m = sub(m, '        else:\n            goal = storage.load_goal', '        else:\n            goal = storage.load_goal')
    m = sub(m, '    except (ValueError, OSError) as e:', '        if x.cmd in ("add", "withdraw", "goal", "import", "recur", "remove"): history.remember(x.data, before)\n    except (ValueError, OSError) as e:')
    yield m
    m = sub(m, 'from .recurring import apply_rule\n', 'from .recurring import apply_rule\nfrom .split import allocate\n')
    m = sub(m, '    x = ap.parse_args()\n', '    sp = sub.add_parser("split"); sp.add_argument("parts", nargs="+")\n    x = ap.parse_args()\n')
    m = sub(m, '        elif x.cmd == "withdraw":', '''        elif x.cmd == "split":
            weights = {}
            for part in x.parts:
                name, eq, w = part.partition("=")
                if not name or not eq or name in weights: raise ValueError(f"bad part: {part}")
                weights[name] = int(w)
            for name, cents in sorted(allocate(ledger.total(), weights).items()): print(f"{name}: {format_money(cents)}")
        elif x.cmd == "withdraw":''')
    yield m
    m = sub(m, '    x = ap.parse_args()\n', '    sub.add_parser("list"); rm = sub.add_parser("remove"); rm.add_argument("id", type=int)\n    x = ap.parse_args()\n')
    m = sub(m, '        elif x.cmd == "split":', '''        elif x.cmd == "list":
            for d in ledger.deposits(): print(f"{d.id} {d.date} {format_money(d.cents)} {d.note}".rstrip())
        elif x.cmd == "remove":
            ledger.remove(x.id); storage.save(x.data, ledger); print(f"Removed {x.id}")
        elif x.cmd == "split":''')
    yield m
    m = sub(m, 'r2.add_argument("--today")', 'r2.add_argument("--today"); r2.add_argument("--json", action="store_true")')
    m = sub(m, '                print(f"Saved: ', '''                if x.json:
                    print(json.dumps({"saved": r["saved"], "target": goal.target_cents, "diff": r["diff"], "state": r["state"],
                                      "needed_per_month": required_monthly(goal, today, r["saved"]),
                                      "projected": when.isoformat() if when else None,
                                      "entries": sum(d.date <= today for d in ledger.deposits())}))
                    return
                print(f"Saved: ''')
    m = sub(m, 'import argparse, sys', 'import argparse, json, sys')
    yield m


for (task, test, files), main in zip(STEPS, mains()):
    files["condo/__main__.py"] = main


def overlay(repo, n):
    for i in range(1, n + 1):
        src = (BASE if i <= 10 else HERE) / f"reference/{i:02}"
        shutil.copytree(src, repo, dirs_exist_ok=True)


def tests(repo, n):
    shutil.rmtree(repo / "tests", ignore_errors=True); (repo / "tests").mkdir()
    (repo / "conftest.py").write_text("")
    for i in range(1, n + 1):
        src = (BASE if i <= 10 else HERE) / f"steps/{i:02}/test.py"
        shutil.copy(src, repo / f"tests/test_step{i:02}.py")
    python = BASE.parent / "token-study/work/boltons/.venv/bin/python"
    return subprocess.run([str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=repo,
                          capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})


if __name__ == "__main__":
    for d in ("steps", "reference"):
        shutil.rmtree(HERE / d, ignore_errors=True)
    for i, (task, test, files) in enumerate(STEPS, 11):
        (HERE / f"steps/{i}").mkdir(parents=True)
        (HERE / f"steps/{i}/task.md").write_text(task)
        (HERE / f"steps/{i}/test.py").write_text(test)
        for name, body in files.items():
            p = HERE / f"reference/{i}" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
    good_all = True
    for n in range(11, 11 + len(STEPS)):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t).resolve()
            overlay(repo, n - 1); before = tests(repo, n)
            overlay(repo, n); after = tests(repo, n)
        good = before.returncode != 0 and after.returncode == 0
        good_all &= good
        print(n, "ok" if good else "BAD", (after.stdout.strip().splitlines() or [after.stderr[-500:]])[-1])
        if after.returncode:
            print(after.stdout[-2500:])
    sys.exit(0 if good_all else 1)
