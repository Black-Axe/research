import unittest

from tipjar.errors import InvalidSplit
from tipjar.split import split_bill, split_cents


class SplitTest(unittest.TestCase):
    def test_even(self):
        self.assertEqual(split_bill("$90.00", 4), [2250, 2250, 2250, 2250])

    def test_extra_cents_go_first(self):
        self.assertEqual(split_cents(100, 3), [34, 33, 33])

    def test_zero_people(self):
        with self.assertRaises(InvalidSplit):
            split_cents(100, 0)


if __name__ == "__main__":
    unittest.main()
