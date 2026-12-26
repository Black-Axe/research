import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import money


class Money(unittest.TestCase):
    def test_totals(self):
        p = Path(tempfile.mkdtemp()) / "ledger.csv"
        p.write_text("date,category,amount\n2026-12-01,food,$12.50\n2026-12-02,food,3\n")
        self.assertEqual(money.parse_amount("$12.50"), 12.5)
        self.assertEqual(money.totals(str(p)), {"food": 15.5})


if __name__ == "__main__":
    unittest.main()
