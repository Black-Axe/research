import subprocess, sys, pathlib
def run(tmp, *a):
    return subprocess.run([sys.executable, "-m", "condo", "--data", str(tmp/"d.json"), *a], capture_output=True, text=True,
                          cwd=pathlib.Path(__file__).resolve().parent.parent)
def test_report(tmp_path):
    run(tmp_path, "goal", "10000", "2027-01-01", "--start-date", "2026-01-01")
    assert run(tmp_path, "report", "--today", "2026-01-01").stdout.splitlines() == [
        "Saved: $0.00", "Target: $10,000.00 by 2027-01-01", "Status: on pace ($0.00)", "Needed per month: $833.34", "Projected: unknown"]
    (tmp_path/"a.csv").write_text("date,amount,note\n2026-01-05,900,a\n2026-02-05,900,b\n2026-03-05,900,c\n")
    assert run(tmp_path, "import", str(tmp_path/"a.csv")).stdout.strip() == "Imported 3, skipped 0"
    assert run(tmp_path, "import", str(tmp_path/"a.csv")).stdout.strip() == "Imported 0, skipped 3"
    out = run(tmp_path, "report", "--today", "2026-04-01").stdout.splitlines()
    assert out[0] == "Saved: $2,700.00" and out[2].startswith("Status: ahead ($") and out[4] == "Projected: 2027-01-01"
    r = run(tmp_path, "import", str(tmp_path/"none.csv")); assert r.returncode == 2 and r.stderr.startswith("error:")
