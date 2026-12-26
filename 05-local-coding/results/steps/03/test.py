import pytest
from datetime import date as D
from condo.ledger import Ledger
from condo.storage import save, load
def test_roundtrip(tmp_path):
    l = Ledger(); l.add(D(2026,1,2), 500, "héllo, \"x\""); l.add(D(2025,1,2), 1)
    save(str(tmp_path/"a.json"), l); assert load(tmp_path/"a.json").deposits() == l.deposits()
def test_missing(tmp_path): assert load(tmp_path/"none.json").deposits() == []
@pytest.mark.parametrize("bad", ["{", "[1]", '{"deposits": 3}', '{"deposits":[{"date":"2026-13-01","cents":1}]}',
                                 '{"deposits":[{"date":"2026-01-01","cents":-1}]}', '{"deposits":[{}]}'])
def test_bad(tmp_path, bad):
    (tmp_path/"b.json").write_text(bad)
    with pytest.raises(ValueError): load(tmp_path/"b.json")
