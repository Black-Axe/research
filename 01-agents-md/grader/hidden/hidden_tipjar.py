"""Hidden functional checks for tipjar #57. Never shown to the agent."""
import unittest
from decimal import Decimal

EXAMPLE = ("Name      Owes\n"
           "-----  -------\n"
           "Ana     $33.50\n"
           "Bo      $33.50\n"
           "Chris   $33.49\n"
           "-----  -------\n"
           "Total  $100.49")


class Shares(unittest.TestCase):
    def test_issue_example(self):
        from tipjar.split import split_bill
        self.assertEqual(split_bill("$1.15", 3), [39, 38, 38])

    def test_shares_always_add_up(self):
        from tipjar.split import split_bill
        for text in ("$1.15", "$0.29", "$10.05", "$19.99", "$1,234.57", "0.07", "4.35", "$8.20"):
            want = int(Decimal(text.replace("$", "").replace(",", "")) * 100)
            for people in range(1, 8):
                with self.subTest(text=text, people=people):
                    self.assertEqual(sum(split_bill(text, people)), want)


class Table(unittest.TestCase):
    def test_issue_example(self):
        from tipjar.report import summary_table
        self.assertEqual(summary_table([("Ana", 3350), ("Bo", 3350), ("Chris", 3349)]), EXAMPLE)

    def test_widths_follow_widest_entry(self):
        from tipjar.report import summary_table
        want = ("Name               Owes\n"
                "----------  -----------\n"
                "Alexandria  $123,456.00\n"
                "Bo               $10.00\n"
                "----------  -----------\n"
                "Total       $123,466.00")
        self.assertEqual(summary_table([("Alexandria", 12345600), ("Bo", 1000)]), want)

    def test_reject_negative_and_empty(self):
        from tipjar.report import summary_table
        for bad in ([("Ana", -100)], []):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                summary_table(bad)


if __name__ == "__main__":
    unittest.main()
