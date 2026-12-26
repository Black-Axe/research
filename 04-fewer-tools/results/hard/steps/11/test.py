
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
