import unittest
from datetime import datetime, timedelta

from shiftplan.durations import parse_duration
from shiftplan.errors import InvalidDuration
from shiftplan.schedule import Shift, conflicts


class DurationsTest(unittest.TestCase):
    def test_forms(self):
        for text in ("1h30m", "90m", "PT1H30M", "1h 30m"):
            self.assertEqual(parse_duration(text), timedelta(minutes=90))

    def test_zero(self):
        with self.assertRaises(InvalidDuration):
            parse_duration("0m")

    def test_back_to_back(self):
        day = datetime(2026, 3, 2)
        shifts = [Shift("ana", day.replace(hour=9), day.replace(hour=13)), Shift("ana", day.replace(hour=13), day.replace(hour=17))]
        self.assertEqual(conflicts(shifts), [])


if __name__ == "__main__":
    unittest.main()
