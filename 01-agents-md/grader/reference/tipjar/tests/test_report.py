import unittest

from tipjar.errors import InvalidAmount
from tipjar.report import summary_table
from tipjar.split import split_bill


class ReportTest(unittest.TestCase):
    def test_table(self):
        self.assertEqual(summary_table([("Bo", 150)]), "Name    Owes\n-----  -----\nBo     $1.50\n-----  -----\nTotal  $1.50")

    def test_negative(self):
        with self.assertRaises(InvalidAmount):
            summary_table([("Bo", -1)])

    def test_shares_add_up(self):
        self.assertEqual(sum(split_bill("$1.15", 3)), 115)


if __name__ == "__main__":
    unittest.main()
