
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
    assert ok(f, "split", "home=2", "car=1") == "car: $33.33\nhome: $66.66"
    for bad in (["a=1", "a=2"], ["a"], ["a=x"], ["=1"], ["a=0"]):
        refused(f, "split", *bad)
