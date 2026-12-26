import unittest

from contacts import book


class FieldsTest(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(book.FIELDS, ("name", "email"))


if __name__ == "__main__":
    unittest.main()
