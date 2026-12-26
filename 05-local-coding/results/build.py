#!/usr/bin/env python3
"""Write steps/ and reference/ from the definitions below, then prove each step's tests fail before and pass after."""
from pathlib import Path
import shutil, subprocess, sys, tempfile, textwrap

HERE = Path(__file__).resolve().parent
BRIEF = """# Condo savings tracker
You are building a small command-line app that tracks savings toward buying a condo: deposits, a goal amount and date,
and whether the saver is on pace. All numbers are made up.
Rules for every step: Python standard library only; package `condo/`; money is always whole cents (int), never float;
dates are `datetime.date`; do not break earlier steps.
"""
STEPS = []
def step(task, test, **files):
    STEPS.append((textwrap.dedent(task).strip() + "\n", textwrap.dedent(test).lstrip(),
                  {f"condo/{n}.py": textwrap.dedent(c).lstrip() for n, c in files.items()}))

step("""
Create `condo/money.py`.
- `parse_amount(text) -> int` cents. Accepts "1234", "1,234.5", "$1,234.50", with surrounding spaces. At most two
  decimals. Commas, if used, must group thousands correctly. Anything else (empty, negative, "12.345", "1,23") raises ValueError.
- `format_money(cents) -> str`: 123450 -> "$1,234.50", -5 -> "-$0.05".
""", """
import pytest
from condo.money import parse_amount, format_money
def test_parse():
    for t, c in [("1234",123400),("1,234.5",123450),(" $1,234.50 ",123450),("0.07",7),("1,000,000",100000000)]:
        assert parse_amount(t) == c and type(parse_amount(t)) is int
@pytest.mark.parametrize("bad", ["", "-5", "12.345", "1,23", "abc", "$", "1.2.3", "1e3", "nan"])
def test_bad(bad):
    with pytest.raises(ValueError): parse_amount(bad)
def test_format():
    assert format_money(123450) == "$1,234.50" and format_money(-5) == "-$0.05" and format_money(0) == "$0.00"
""", __init__="", money=r'''
import re
def parse_amount(text):
    m = re.fullmatch(r"\s*\$?((?:\d{1,3}(?:,\d{3})+)|\d+)(?:\.(\d{1,2}))?\s*", text, re.ASCII)
    if not m: raise ValueError(f"not an amount: {text!r}")
    return int(m[1].replace(",", "")) * 100 + int((m[2] or "").ljust(2, "0") or 0)
def format_money(cents):
    return f"{'-' if cents < 0 else ''}${abs(cents)//100:,}.{abs(cents)%100:02}"
''')

step("""
Create `condo/ledger.py`.
- `Deposit`: immutable record with `date`, `cents`, `note` (default "").
- `Ledger()`: `add(date, cents, note="")` returns the Deposit; cents must be a positive int (not bool), else ValueError.
  `deposits()` returns a new list sorted by date (same date keeps the order added). `total(until=None)` sums cents,
  counting only deposits dated on or before `until` when given.
""", """
import pytest, dataclasses
from datetime import date as D
from condo.ledger import Ledger
def test_ledger():
    l = Ledger(); l.add(D(2026,3,1), 500, "b"); l.add(D(2026,1,1), 200); l.add(D(2026,3,1), 100, "c")
    assert [d.cents for d in l.deposits()] == [200,500,100]
    assert l.total() == 800 and l.total(D(2026,2,1)) == 200 and l.total(D(2026,3,1)) == 800
    l.deposits().clear(); assert len(l.deposits()) == 3
    with pytest.raises(dataclasses.FrozenInstanceError): l.deposits()[0].cents = 1
@pytest.mark.parametrize("bad", [0, -1, 1.5, True])
def test_bad(bad):
    with pytest.raises(ValueError): Ledger().add(D(2026,1,1), bad)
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
    def deposits(self): return sorted(self._items, key=lambda d: d.date)
    def total(self, until=None): return sum(d.cents for d in self._items if until is None or d.date <= until)
''')

step("""
Create `condo/storage.py`.
- `save(path, ledger)` writes JSON (dates as YYYY-MM-DD). `path` may be a str or Path.
- `load(path) -> Ledger`. A missing file gives an empty ledger. A file that is not valid saved data (bad JSON, wrong
  shape, bad date or amount) raises ValueError.
""", """
import pytest
from datetime import date as D
from condo.ledger import Ledger
from condo.storage import save, load
def test_roundtrip(tmp_path):
    l = Ledger(); l.add(D(2026,1,2), 500, "héllo, \\"x\\""); l.add(D(2025,1,2), 1)
    save(str(tmp_path/"a.json"), l); assert load(tmp_path/"a.json").deposits() == l.deposits()
def test_missing(tmp_path): assert load(tmp_path/"none.json").deposits() == []
@pytest.mark.parametrize("bad", ["{", "[1]", '{"deposits": 3}', '{"deposits":[{"date":"2026-13-01","cents":1}]}',
                                 '{"deposits":[{"date":"2026-01-01","cents":-1}]}', '{"deposits":[{}]}'])
def test_bad(tmp_path, bad):
    (tmp_path/"b.json").write_text(bad)
    with pytest.raises(ValueError): load(tmp_path/"b.json")
""", storage='''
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
''')

step("""
Create `condo/goal.py`.
- `Goal(target_cents, target_date, start_date, start_cents=0)`, immutable. ValueError if target_cents <= 0,
  start_cents < 0, or target_date is not after start_date.
- `months_left(goal, today) -> int`: whole calendar months from today to target_date (2026-01-15 to 2026-03-15 is 2,
  to 2026-03-14 is 1), never less than 1.
- `required_monthly(goal, today, saved_cents) -> int`: what must be saved each remaining month, rounded up to a cent;
  0 once saved_cents reaches the target.
""", """
import pytest
from datetime import date as D
from condo.goal import Goal, months_left, required_monthly
G = Goal(1000000, D(2028,6,1), D(2026,6,1))
def test_months():
    g = Goal(100, D(2026,3,15), D(2026,1,1))
    assert months_left(g, D(2026,1,15)) == 2 and months_left(g, D(2026,1,16)) == 1
    assert months_left(g, D(2026,3,15)) == 1 and months_left(g, D(2027,1,1)) == 1
def test_required():
    assert required_monthly(G, D(2026,6,1), 0) == 41667
    assert required_monthly(G, D(2026,6,1), 1000000) == 0 and required_monthly(G, D(2026,6,1), 2000000) == 0
@pytest.mark.parametrize("args", [(0,D(2027,1,1),D(2026,1,1)), (1,D(2026,1,1),D(2026,1,1)), (1,D(2027,1,1),D(2026,1,1),-1)])
def test_bad(args):
    with pytest.raises(ValueError): Goal(*args)
""", goal='''
from dataclasses import dataclass
from datetime import date
@dataclass(frozen=True)
class Goal:
    target_cents: int
    target_date: date
    start_date: date
    start_cents: int = 0
    def __post_init__(self):
        if self.target_cents <= 0 or self.start_cents < 0 or self.target_date <= self.start_date: raise ValueError("bad goal")
def months_left(goal, today):
    t = goal.target_date
    return max(1, (t.year - today.year) * 12 + t.month - today.month - (t.day < today.day))
def required_monthly(goal, today, saved_cents):
    return max(0, -(-(goal.target_cents - saved_cents) // months_left(goal, today)))
''')

step("""
Create `condo/pace.py` with `status(goal, ledger, today) -> dict`:
- `saved`: goal.start_cents plus deposits dated on or before today.
- `expected`: a straight line by days from start_cents on start_date to target_cents on target_date, rounded down;
  held at start_cents before the start and target_cents after the end.
- `diff`: saved - expected.
- `state`: "on pace" if diff is within 1% of target_cents either way (inclusive), else "ahead" or "behind".
""", """
from datetime import date as D
from condo.goal import Goal
from condo.ledger import Ledger
from condo.pace import status
G = Goal(100000, D(2026,4,11), D(2026,1,1), 10000)  # 100 days
def L(*x):
    l = Ledger()
    for d, c in x: l.add(d, c)
    return l
def test_line():
    s = status(G, L(), D(2026,2,20)); assert (s["expected"], s["saved"], s["diff"], s["state"]) == (55000,10000,-45000,"behind")
def test_edges():
    assert status(G, L(), D(2025,1,1))["expected"] == 10000 and status(G, L(), D(2027,1,1))["expected"] == 100000
def test_states():
    day = D(2026,2,20)
    assert status(G, L((day,46000)), day)["state"] == "on pace" and status(G, L((day,44000)), day)["state"] == "on pace"
    assert status(G, L((day,46001)), day)["state"] == "ahead" and status(G, L((day,43999)), day)["state"] == "behind"
    assert status(G, L((D(2026,2,21),90000)), day)["saved"] == 10000
""", pace='''
def status(goal, ledger, today):
    total = (goal.target_date - goal.start_date).days
    gone = min(max((today - goal.start_date).days, 0), total)
    expected = goal.start_cents + (goal.target_cents - goal.start_cents) * gone // total
    saved = goal.start_cents + ledger.total(today)
    diff = saved - expected
    state = "on pace" if abs(diff) * 100 <= goal.target_cents else "ahead" if diff > 0 else "behind"
    return {"saved": saved, "expected": expected, "diff": diff, "state": state}
''')

step("""
Create `condo/report.py` with `monthly(ledger, start, end) -> list[tuple[str, int]]`: one ("YYYY-MM", cents) pair for
every calendar month from start's month to end's month inclusive, zero months included. Only deposits dated within
start..end (inclusive) count. end before start gives [].
""", """
from datetime import date as D
from condo.ledger import Ledger
from condo.report import monthly
def test_monthly():
    l = Ledger()
    for d, c in [(D(2025,11,1),1),(D(2025,11,20),2),(D(2026,1,31),4),(D(2026,2,1),8)]: l.add(d, c)
    assert monthly(l, D(2025,11,10), D(2026,1,31)) == [("2025-11",2),("2025-12",0),("2026-01",4)]
    assert monthly(l, D(2026,3,1), D(2026,1,1)) == [] and monthly(l, D(2026,2,2), D(2026,2,1)) == []
""", report='''
def monthly(ledger, start, end):
    if end < start: return []
    out, y, m = {}, start.year, start.month
    while (y, m) <= (end.year, end.month):
        out[f"{y:04}-{m:02}"] = 0
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for d in ledger.deposits():
        if start <= d.date <= end: out[d.date.strftime("%Y-%m")] += d.cents
    return list(out.items())
''')

step("""
Create `condo/forecast.py` with `projected_date(goal, ledger, today)`:
- If saved (start_cents plus deposits up to today) already reaches the target: return today.
- Otherwise take the average, rounded down, of the deposit totals of the three full calendar months before today's
  month (a month with no deposits counts as zero). If the average is 0 return None.
- Return the first day of the month that is n months after today's month, n = remaining / average rounded up.
""", """
from datetime import date as D
from condo.goal import Goal
from condo.ledger import Ledger
from condo.forecast import projected_date
G = Goal(100000, D(2028,1,1), D(2026,1,1), 10000)
def L(*x):
    l = Ledger()
    for d, c in x: l.add(d, c)
    return l
def test_forecast():
    l = L((D(2026,1,5),10000),(D(2026,3,31),20000),(D(2026,4,2),5000))
    assert projected_date(G, l, D(2026,4,15)) == D(2027,1,1)  # saved 45000, avg 10000, 6 months -> 2026-10
""", forecast='''
from datetime import date, timedelta
from .report import monthly
def projected_date(goal, ledger, today):
    remaining = goal.target_cents - goal.start_cents - ledger.total(today)
    if remaining <= 0: return today
    end = today.replace(day=1) - timedelta(days=1)
    y, m = today.year, today.month - 3
    if m < 1: y, m = y - 1, m + 12
    avg = sum(c for _, c in monthly(ledger, date(y, m, 1), end)) // 3
    if avg == 0: return None
    total = today.month - 1 + -(-remaining // avg)
    return date(today.year + total // 12, total % 12 + 1, 1)
''')
# the expected date above, worked by hand: remaining 100000-10000-35000 = 55000, avg (10000+0+20000)//3 = 10000, n = 6
STEPS[-1] = (STEPS[-1][0], STEPS[-1][1].replace("D(2027,1,1)  # saved 45000, avg 10000, 6 months -> 2026-10", "D(2026,10,1)") + textwrap.dedent("""
def test_met_none_and_year_wrap():
    assert projected_date(G, L((D(2026,1,1),90000)), D(2026,4,15)) == D(2026,4,15)
    assert projected_date(G, L((D(2026,4,1),500)), D(2026,4,15)) is None
    assert projected_date(G, L((D(2025,11,1),30000)), D(2026,1,15)) == D(2026,7,1)
"""), STEPS[-1][2])

step("""
Create `condo/importer.py` with `import_csv(ledger, text) -> (added, skipped)`.
- First line is the header `date,amount,note` (the note column may be quoted and contain commas). Amounts are parsed
  like `parse_amount`. Blank lines are ignored.
- A row equal to a deposit already in the ledger, or to an earlier row of the same file (same date, cents and note), is skipped.
- Any bad header or row raises ValueError whose message contains "line N" (header is line 1), and the ledger is left unchanged.
""", """
import pytest
from datetime import date as D
from condo.ledger import Ledger
from condo.importer import import_csv
def test_import():
    l = Ledger(); l.add(D(2026,1,1), 500, "a")
    text = 'date,amount,note\\n2026-01-01,5,a\\n\\n2026-01-02,"$1,000.50","x, y"\\n2026-01-02,1000.50,"x, y"\\n2026-01-03,1,\\n'
    assert import_csv(l, text) == (2, 2) and l.total() == 500 + 100050 + 100
@pytest.mark.parametrize("text,n", [("a,b,c\\n",1), ("date,amount,note\\n2026-01-01,5,a\\nbad,5,a\\n",3),
                                    ("date,amount,note\\n2026-01-01,-5,a\\n",2), ("date,amount,note\\n2026-01-01,5\\n",2),
                                    ("date,amount,note\\n2026-01-01,0,z\\n",2)])
def test_bad(text, n):
    l = Ledger()
    with pytest.raises(ValueError, match=f"line {n}"): import_csv(l, text)
    assert l.deposits() == []
""", importer='''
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
            key = (date.fromisoformat(day), parse_amount(amount), note)
            if key[1] <= 0: raise ValueError("zero")
        except ValueError as e: raise ValueError(f"line {reader.line_num}: {e}")
        if key in seen: skipped += 1
        else: seen.add(key); new.append(key)
    for key in new: ledger.add(*key)
    return len(new), skipped
''')

step("""
Add a command line: `python -m condo --data FILE <command>`.
- `add DATE AMOUNT [--note TEXT]` prints `Added $X on DATE`.
- `goal TARGET DATE --start-date DATE [--start AMOUNT]` saves the goal in the same data file and prints `Goal $X by DATE`.
- `status [--today DATE]` prints `Saved $X of $T (STATE)`; without a goal it is an error.
Errors (bad amount, date, data file, or no goal) print one line starting `error:` to stderr and exit with code 2.
In `condo/storage.py`, `save(path, ledger)` must keep any saved goal; add `save_goal(path, goal)` and
`load_goal(path) -> Goal or None`. `save_goal` must keep the deposits.
""", """
import subprocess, sys, pathlib
from datetime import date as D
def run(tmp, *a):
    return subprocess.run([sys.executable, "-m", "condo", "--data", str(tmp/"d.json"), *a], capture_output=True, text=True,
                          cwd=pathlib.Path(__file__).resolve().parent.parent)
def test_cli(tmp_path):
    r = run(tmp_path, "status", "--today", "2026-02-01"); assert r.returncode == 2 and r.stderr.startswith("error:")
    assert run(tmp_path, "add", "2026-01-05", "$1,000", "--note", "n").stdout.strip() == "Added $1,000.00 on 2026-01-05"
    assert run(tmp_path, "goal", "10000", "2027-01-01", "--start-date", "2026-01-01").stdout.strip() == "Goal $10,000.00 by 2027-01-01"
    assert run(tmp_path, "add", "2026-01-06", "1").returncode == 0
    assert run(tmp_path, "status", "--today", "2026-02-01").stdout.strip() == "Saved $1,001.00 of $10,000.00 (ahead)"
    from condo.storage import load, load_goal
    assert load(tmp_path/"d.json").total() == 100100 and load_goal(tmp_path/"d.json").target_date == D(2027,1,1)
    for bad in (["add", "2026-01-05", "x"], ["add", "nope", "1"], ["goal", "1", "2020-01-01", "--start-date", "2026-01-01"]):
        r = run(tmp_path, *bad); assert r.returncode == 2 and r.stderr.startswith("error:") and len(r.stderr.strip().splitlines()) == 1
""", storage='''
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
def _rows(ledger):
    return [{"date": d.date.isoformat(), "cents": d.cents, "note": d.note} for d in ledger.deposits()]
def save(path, ledger):
    data = _read(path); data["deposits"] = _rows(ledger)
    Path(path).write_text(json.dumps(data))
def load(path):
    ledger = Ledger()
    try:
        for d in _read(path)["deposits"]: ledger.add(date.fromisoformat(d["date"]), d["cents"], d.get("note", ""))
    except (KeyError, TypeError, AttributeError) as e: raise ValueError(f"bad data file: {e}")
    return ledger
def save_goal(path, goal):
    data = _read(path)
    data["goal"] = [goal.target_cents, goal.target_date.isoformat(), goal.start_date.isoformat(), goal.start_cents]
    Path(path).write_text(json.dumps(data))
def load_goal(path):
    g = _read(path).get("goal")
    return None if g is None else Goal(g[0], date.fromisoformat(g[1]), date.fromisoformat(g[2]), g[3])
''', __main__='''
import argparse, sys
from datetime import date
from . import storage
from .goal import Goal
from .money import parse_amount, format_money
from .pace import status
def main():
    ap = argparse.ArgumentParser(prog="condo"); ap.add_argument("--data", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("date"); a.add_argument("amount"); a.add_argument("--note", default="")
    g = sub.add_parser("goal"); g.add_argument("target"); g.add_argument("date"); g.add_argument("--start-date", required=True); g.add_argument("--start", default="0")
    s = sub.add_parser("status"); s.add_argument("--today")
    x = ap.parse_args()
    try:
        ledger = storage.load(x.data)
        if x.cmd == "add":
            d = ledger.add(date.fromisoformat(x.date), parse_amount(x.amount), x.note); storage.save(x.data, ledger)
            print(f"Added {format_money(d.cents)} on {d.date}")
        elif x.cmd == "goal":
            goal = Goal(parse_amount(x.target), date.fromisoformat(x.date), date.fromisoformat(x.start_date), parse_amount(x.start))
            storage.save_goal(x.data, goal); print(f"Goal {format_money(goal.target_cents)} by {goal.target_date}")
        else:
            goal = storage.load_goal(x.data)
            if goal is None: raise ValueError("no goal set")
            r = status(goal, ledger, date.fromisoformat(x.today) if x.today else date.today())
            print(f"Saved {format_money(r['saved'])} of {format_money(goal.target_cents)} ({r['state']})")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(2)
main()
''')

step("""
Add the command `report [--today DATE]`, printing exactly these five lines:
    Saved: $X
    Target: $T by DATE
    Status: STATE ($D)            (D is saved minus expected, e.g. -$45.00)
    Needed per month: $N
    Projected: DATE               (or "Projected: unknown" when there is no projection)
Also add `import FILE`, which imports a CSV file into the data file and prints `Imported A, skipped S`. A missing or
bad CSV file is an error like the others.
""", """
import subprocess, sys, pathlib
def run(tmp, *a):
    return subprocess.run([sys.executable, "-m", "condo", "--data", str(tmp/"d.json"), *a], capture_output=True, text=True,
                          cwd=pathlib.Path(__file__).resolve().parent.parent)
def test_report(tmp_path):
    run(tmp_path, "goal", "10000", "2027-01-01", "--start-date", "2026-01-01")
    assert run(tmp_path, "report", "--today", "2026-01-01").stdout.splitlines() == [
        "Saved: $0.00", "Target: $10,000.00 by 2027-01-01", "Status: on pace ($0.00)", "Needed per month: $833.34", "Projected: unknown"]
    (tmp_path/"a.csv").write_text("date,amount,note\\n2026-01-05,900,a\\n2026-02-05,900,b\\n2026-03-05,900,c\\n")
    assert run(tmp_path, "import", str(tmp_path/"a.csv")).stdout.strip() == "Imported 3, skipped 0"
    assert run(tmp_path, "import", str(tmp_path/"a.csv")).stdout.strip() == "Imported 0, skipped 3"
    out = run(tmp_path, "report", "--today", "2026-04-01").stdout.splitlines()
    assert out[0] == "Saved: $2,700.00" and out[2].startswith("Status: ahead ($") and out[4] == "Projected: 2027-01-01"
    r = run(tmp_path, "import", str(tmp_path/"none.csv")); assert r.returncode == 2 and r.stderr.startswith("error:")
""")
main_ref = STEPS[-2][2]["condo/__main__.py"]
for a, b in [("from . import storage\n", "from pathlib import Path\nfrom . import storage\nfrom .forecast import projected_date\nfrom .goal import required_monthly\nfrom .importer import import_csv\n"),
             ('    x = ap.parse_args()\n', '    r2 = sub.add_parser("report"); r2.add_argument("--today")\n    i = sub.add_parser("import"); i.add_argument("file")\n    x = ap.parse_args()\n'),
             ('        else:\n            goal = storage.load_goal', '''        elif x.cmd == "import":
            added, skipped = import_csv(ledger, Path(x.file).read_text()); storage.save(x.data, ledger)
            print(f"Imported {added}, skipped {skipped}")
        else:
            goal = storage.load_goal'''),
             ('date.fromisoformat(x.today) if x.today else date.today())\n            print(f"Saved', '''(today := date.fromisoformat(x.today) if x.today else date.today()))
            if x.cmd == "report":
                when = projected_date(goal, ledger, today)
                print(f"Saved: {format_money(r['saved'])}\\nTarget: {format_money(goal.target_cents)} by {goal.target_date}")
                print(f"Status: {r['state']} ({format_money(r['diff'])})\\nNeeded per month: {format_money(required_monthly(goal, today, r['saved']))}")
                print(f"Projected: {when or 'unknown'}")
                return
            print(f"Saved'''),
             ("except ValueError as e:", "except (ValueError, OSError) as e:")]:
    assert main_ref.count(a) == 1, a
    main_ref = main_ref.replace(a, b)
STEPS[-1][2]["condo/__main__.py"] = main_ref

def overlay(repo, n):
    for _, _, files in STEPS[:n]:
        for name, body in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True); (repo / name).write_text(body)

def run_tests(repo, n):
    (repo / "tests").mkdir(exist_ok=True)
    for i, (_, test, _) in enumerate(STEPS[:n], 1): (repo / f"tests/test_step{i:02}.py").write_text(test)
    venv = HERE.parent / "token-study/work/boltons/.venv/bin/python"
    return subprocess.run([str(venv), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=repo, capture_output=True, text=True,
                          env={"PYTHONPATH": str(repo), "PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})

if __name__ == "__main__":
    for d in ("steps", "reference"): shutil.rmtree(HERE / d, ignore_errors=True)
    (HERE / "BRIEF.md").write_text(BRIEF)
    for i, (task, test, files) in enumerate(STEPS, 1):
        (HERE / f"steps/{i:02}").mkdir(parents=True)
        (HERE / f"steps/{i:02}/task.md").write_text(task); (HERE / f"steps/{i:02}/test.py").write_text(test)
        for name, body in files.items():
            p = HERE / f"reference/{i:02}" / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(body)
    ok = True
    for n in range(1, len(STEPS) + 1):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t); (repo / "condo").mkdir(); overlay(repo, n - 1); before = run_tests(repo, n)
            overlay(repo, n); after = run_tests(repo, n)
            good = before.returncode != 0 and after.returncode == 0
            ok &= good
            print(n, "ok" if good else "BAD", after.stdout.strip().splitlines()[-1])
            if after.returncode: print(after.stdout[-1500:])
    sys.exit(0 if ok else 1)
