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
