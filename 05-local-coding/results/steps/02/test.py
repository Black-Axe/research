import pytest, dataclasses
from datetime import date as D
from condo.ledger import Ledger
def test_ledger():
    l = Ledger(); l.add(D(2026,3,1), 500, "b"); l.add(D(2026,1,1), 200); l.add(D(2026,3,1), 100, "c")
    assert [d.cents for d in l.deposits()] == [200,500,100]
    assert l.total() == 800 and l.total(D(2026,2,1)) == 200 and l.total(D(2026,3,1)) == 800
    l.deposits().clear(); assert len(l.deposits()) == 3
    with pytest.raises(dataclasses.FrozenInstanceError): l.deposits()[0].cents = 1
@pytest.mark.parametrize("bad", [0, -1, 1.5, True])
def test_bad(bad):
    with pytest.raises(ValueError): Ledger().add(D(2026,1,1), bad)
