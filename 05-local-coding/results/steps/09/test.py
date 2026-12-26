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
