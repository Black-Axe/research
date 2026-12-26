import unittest

import pantry


class MetaTest(unittest.TestCase):
    def test_version(self):
        self.assertEqual(pantry.__version__, "0.3.0")


if __name__ == "__main__":
    unittest.main()
