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
    assert projected_date(G, l, D(2026,4,15)) == D(2026,10,1)

def test_met_none_and_year_wrap():
    assert projected_date(G, L((D(2026,1,1),90000)), D(2026,4,15)) == D(2026,4,15)
    assert projected_date(G, L((D(2026,4,1),500)), D(2026,4,15)) is None
    assert projected_date(G, L((D(2025,11,1),30000)), D(2026,1,15)) == D(2026,7,1)
