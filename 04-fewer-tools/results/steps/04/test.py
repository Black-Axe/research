import pytest
from datetime import date as D
from condo.goal import Goal, months_left, required_monthly
G = Goal(1000000, D(2028,6,1), D(2026,6,1))
def test_months():
    g = Goal(100, D(2026,3,15), D(2026,1,1))
    assert months_left(g, D(2026,1,15)) == 2 and months_left(g, D(2026,1,16)) == 1
    assert months_left(g, D(2026,3,15)) == 1 and months_left(g, D(2027,1,1)) == 1
def test_required():
    assert required_monthly(G, D(2026,6,1), 0) == 41667
    assert required_monthly(G, D(2026,6,1), 1000000) == 0 and required_monthly(G, D(2026,6,1), 2000000) == 0
@pytest.mark.parametrize("args", [(0,D(2027,1,1),D(2026,1,1)), (1,D(2026,1,1),D(2026,1,1)), (1,D(2027,1,1),D(2026,1,1),-1)])
def test_bad(args):
    with pytest.raises(ValueError): Goal(*args)
