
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
