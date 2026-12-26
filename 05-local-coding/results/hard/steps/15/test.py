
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

import json
def test_ids(tmp_path):
    f = tmp_path / "d.json"
    ok(f, "add", "2027-02-01", "20", "--note", "b"); ok(f, "add", "2027-01-01", "10")
    ok(f, "withdraw", "2027-03-01", "25")
    assert ok(f, "list") == "2 2027-01-01 $10.00\n1 2027-02-01 $20.00 b\n3 2027-03-01 -$25.00"
    refused(f, "remove", "1"); refused(f, "remove", "9")
    assert ok(f, "remove", "3") == "Removed 3"
    ok(f, "add", "2027-04-01", "1")
    assert ok(f, "list").splitlines()[-1] == "4 2027-04-01 $1.00"
    ok(f, "undo"); ok(f, "undo")
    assert ok(f, "list").splitlines()[-1] == "3 2027-03-01 -$25.00"
def test_old_file(tmp_path):
    f = tmp_path / "d.json"
    f.write_text(json.dumps({"deposits": [{"date": "2027-02-01", "cents": 5, "note": ""}, {"date": "2027-01-01", "cents": 7, "note": "x"}]}))
    assert ok(f, "list") == "2 2027-01-01 $0.07 x\n1 2027-02-01 $0.05"
    ok(f, "add", "2027-03-01", "1")
    assert ok(f, "list").splitlines()[-1] == "3 2027-03-01 $1.00"
