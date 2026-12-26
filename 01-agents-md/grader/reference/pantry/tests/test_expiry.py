import unittest
from datetime import date

from pantry.errors import InvalidDate
from pantry.expiry import expiring, parse_date
from pantry.items import load_items


class ExpiryTest(unittest.TestCase):
    def test_formats(self):
        for text in ("2026-03-04", "04/03/2026", "4 Mar 2026"):
            self.assertEqual(parse_date(text), date(2026, 3, 4))

    def test_impossible_date(self):
        with self.assertRaises(InvalidDate):
            parse_date("31/02/2026")

    def test_expiring(self):
        items = load_items("name,quantity,best_before\na,1 pcs,2026-03-03\nb,1 pcs,\nc,1 pcs,1 Mar 2026\n")
        self.assertEqual([i.name for i in expiring(items, date(2026, 3, 1), 2)], ["c", "a"])

    def test_upper_case_units(self):
        self.assertEqual(load_items("name,quantity,best_before\nrice,2 KG,\n")[0].unit, "kg")


if __name__ == "__main__":
    unittest.main()
