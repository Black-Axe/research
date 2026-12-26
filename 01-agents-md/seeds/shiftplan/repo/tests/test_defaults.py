import unittest

from shiftplan import schedule


class DefaultsTest(unittest.TestCase):
    def test_default_shift_length(self):
        self.assertEqual(schedule.DEFAULT_SHIFT_HOURS, 8)


if __name__ == "__main__":
    unittest.main()
