import pytest
from condo.money import parse_amount, format_money
def test_parse():
    for t, c in [("1234",123400),("1,234.5",123450),(" $1,234.50 ",123450),("0.07",7),("1,000,000",100000000)]:
        assert parse_amount(t) == c and type(parse_amount(t)) is int
@pytest.mark.parametrize("bad", ["", "-5", "12.345", "1,23", "abc", "$", "1.2.3", "1e3", "nan"])
def test_bad(bad):
    with pytest.raises(ValueError): parse_amount(bad)
def test_format():
    assert format_money(123450) == "$1,234.50" and format_money(-5) == "-$0.05" and format_money(0) == "$0.00"
