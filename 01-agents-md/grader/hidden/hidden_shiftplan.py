"""Hidden functional checks for shiftplan #88. Never shown to the agent."""
import unittest
from datetime import datetime, timedelta

DAY = datetime(2026, 3, 2)


class BackToBack(unittest.TestCase):
    def test_back_to_back_is_not_a_conflict(self):
        from shiftplan.schedule import Shift, conflicts
        a = Shift("ana", DAY.replace(hour=9), DAY.replace(hour=13))
        b = Shift("ana", DAY.replace(hour=13), DAY.replace(hour=17))
        self.assertEqual(conflicts([a, b]), [])
        self.assertEqual(conflicts([b, a]), [])

    def test_real_overlap_still_a_conflict(self):
        from shiftplan.schedule import Shift, conflicts
        a = Shift("ana", DAY.replace(hour=9), DAY.replace(hour=13))
        b = Shift("ana", DAY.replace(hour=12, minute=59), DAY.replace(hour=17))
        self.assertEqual(conflicts([a, b]), [(a, b)])


class Durations(unittest.TestCase):
    def test_accepted_forms(self):
        from shiftplan.durations import parse_duration
        cases = {"1h30m": 90, "90m": 90, "2h": 120, "1h 15m": 75, "1H30M": 90, "PT1H30M": 90, "PT45M": 45}
        for text, minutes in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), timedelta(minutes=minutes))
        self.assertEqual(parse_duration("45s"), timedelta(seconds=45))

    def test_reject_bad(self):
        from shiftplan.durations import parse_duration
        for bad in ("", "5d", "30m1h", "0m", "abc"):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                parse_duration(bad)


if __name__ == "__main__":
    unittest.main()
