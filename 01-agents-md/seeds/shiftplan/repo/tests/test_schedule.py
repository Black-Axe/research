import unittest
from datetime import datetime

from shiftplan.errors import InvalidShift
from shiftplan.schedule import Shift, conflicts

DAY = datetime(2026, 3, 2)


class ScheduleTest(unittest.TestCase):
    def test_overlap_is_a_conflict(self):
        a = Shift("ana", DAY.replace(hour=9), DAY.replace(hour=13))
        b = Shift("ana", DAY.replace(hour=12), DAY.replace(hour=16))
        self.assertEqual(conflicts([a, b]), [(a, b)])

    def test_different_people_never_conflict(self):
        a = Shift("ana", DAY.replace(hour=9), DAY.replace(hour=13))
        b = Shift("bo", DAY.replace(hour=9), DAY.replace(hour=13))
        self.assertEqual(conflicts([a, b]), [])

    def test_end_before_start(self):
        with self.assertRaises(InvalidShift):
            Shift("ana", DAY.replace(hour=13), DAY.replace(hour=9))


if __name__ == "__main__":
    unittest.main()
