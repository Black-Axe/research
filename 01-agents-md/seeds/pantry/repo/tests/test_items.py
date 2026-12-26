import unittest

from pantry.errors import InvalidItem
from pantry.items import load_items, parse_row


class ItemsTest(unittest.TestCase):
    def test_parse_row(self):
        item = parse_row(["Oats", "500 g", "2027-01-10"])
        self.assertEqual((item.name, item.amount, item.unit, item.best_before), ("oats", 500.0, "g", "2027-01-10"))

    def test_load_items_skips_blank_lines(self):
        items = load_items("name,quantity,best_before\noats,500 g,\n\nmilk,1 l,2026-12-20\n")
        self.assertEqual([i.name for i in items], ["oats", "milk"])
        self.assertIsNone(items[0].best_before)

    def test_missing_quantity(self):
        with self.assertRaises(InvalidItem):
            parse_row(["oats"])


if __name__ == "__main__":
    unittest.main()
