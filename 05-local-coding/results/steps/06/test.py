from datetime import date as D
from condo.ledger import Ledger
from condo.report import monthly
def test_monthly():
    l = Ledger()
    for d, c in [(D(2025,11,1),1),(D(2025,11,20),2),(D(2026,1,31),4),(D(2026,2,1),8)]: l.add(d, c)
    assert monthly(l, D(2025,11,10), D(2026,1,31)) == [("2025-11",2),("2025-12",0),("2026-01",4)]
    assert monthly(l, D(2026,3,1), D(2026,1,1)) == [] and monthly(l, D(2026,2,2), D(2026,2,1)) == []
