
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
