import unittest

from contacts.book import load_contacts
from contacts.errors import BadPhone
from contacts.phones import normalize_phone


class PhonesTest(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(normalize_phone("(415) 555-2671"), "+14155552671")
        self.assertEqual(normalize_phone("0044 20 7946 0958"), "+442079460958")

    def test_bad(self):
        with self.assertRaises(BadPhone):
            normalize_phone("call me")

    def test_semicolons(self):
        self.assertEqual(load_contacts("name;email\nAna;ana@example.com\n")[0].name, "Ana")


if __name__ == "__main__":
    unittest.main()
