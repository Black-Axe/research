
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
    assert import_csv(l, "date,amount,note\n2027-02-01,(5.00),x\n2027-02-01,10.00,y\n") == (2, 0)
    assert l.total() == 500
    with pytest.raises(ValueError): import_csv(l, "date,amount,note\n2027-03-01,1.00,z\n2027-03-02,(100.00),big\n")
    assert l.total() == 500
def test_cli(tmp_path):
    f = tmp_path / "d.json"
    ok(f, "add", "2027-01-05", "100")
    assert ok(f, "withdraw", "2027-01-06", "40") == "Withdrew $40.00 on 2027-01-06"
    refused(f, "withdraw", "2027-01-07", "60.01")
    ok(f, "goal", "1000", "2028-01-01", "--start-date", "2027-01-01")
    ok(f, "withdraw", "2027-02-01", "60")
    assert "Projected: unknown" in ok(f, "report", "--today", "2027-04-15")
