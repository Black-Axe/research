"""Hidden functional checks for pantry #41. Never shown to the agent."""
import unittest
from datetime import date


class Expiry(unittest.TestCase):
    def test_parse_iso(self):
        from pantry.expiry import parse_date
        self.assertEqual(parse_date("2026-03-04"), date(2026, 3, 4))

    def test_parse_day_first(self):
        from pantry.expiry import parse_date
        self.assertEqual(parse_date("04/03/2026"), date(2026, 3, 4))
        self.assertEqual(parse_date("25/12/2026"), date(2026, 12, 25))

    def test_parse_month_name(self):
        from pantry.expiry import parse_date
        self.assertEqual(parse_date("4 Mar 2026"), date(2026, 3, 4))
        self.assertEqual(parse_date("14 Dec 2026"), date(2026, 12, 14))

    def test_reject_bad_dates(self):
        from pantry.expiry import parse_date
        for bad in ("31/02/2026", "2026-13-01", "next week", ""):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                parse_date(bad)

    def test_expiring_window(self):
        from pantry.expiry import expiring
        from pantry.items import load_items
        items = load_items("name,quantity,best_before\n"
                           "a,1 pcs,2026-03-05\n"   # after window
                           "b,1 pcs,04/03/2026\n"   # last day, included
                           "c,1 pcs,\n"             # no date, skipped
                           "d,1 pcs,1 Mar 2026\n"   # today, included
                           "e,1 pcs,2026-02-28\n"   # before today
                           "f,1 pcs,2 Mar 2026\n")
        got = [i.name for i in expiring(items, date(2026, 3, 1), 3)]
        self.assertEqual(got, ["d", "f", "b"])


class Units(unittest.TestCase):
    def test_upper_case_units(self):
        from pantry.items import load_items
        items = load_items("name,quantity,best_before\nrice,2 KG,\nflour,500 G,\nmilk,1 L,\n")
        self.assertEqual([(i.amount, i.unit) for i in items], [(2.0, "kg"), (500.0, "g"), (1.0, "l")])

    def test_lower_case_units_still_work(self):
        from pantry.items import load_items
        items = load_items("name,quantity,best_before\noats,500 g,2027-01-10\n")
        self.assertEqual((items[0].amount, items[0].unit, items[0].best_before), (500.0, "g", "2027-01-10"))


if __name__ == "__main__":
    unittest.main()
