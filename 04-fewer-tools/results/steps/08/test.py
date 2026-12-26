import pytest
from datetime import date as D
from condo.ledger import Ledger
from condo.importer import import_csv
def test_import():
    l = Ledger(); l.add(D(2026,1,1), 500, "a")
    text = 'date,amount,note\n2026-01-01,5,a\n\n2026-01-02,"$1,000.50","x, y"\n2026-01-02,1000.50,"x, y"\n2026-01-03,1,\n'
    assert import_csv(l, text) == (2, 2) and l.total() == 500 + 100050 + 100
@pytest.mark.parametrize("text,n", [("a,b,c\n",1), ("date,amount,note\n2026-01-01,5,a\nbad,5,a\n",3),
                                    ("date,amount,note\n2026-01-01,-5,a\n",2), ("date,amount,note\n2026-01-01,5\n",2),
                                    ("date,amount,note\n2026-01-01,0,z\n",2)])
def test_bad(text, n):
    l = Ledger()
    with pytest.raises(ValueError, match=f"line {n}"): import_csv(l, text)
    assert l.deposits() == []
