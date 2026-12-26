import unittest

from contacts.book import load_contacts
from contacts.errors import BadFile


class BookTest(unittest.TestCase):
    def test_comma(self):
        people = load_contacts("name,email,phone\nAna,ana@example.com,555 0100\n")
        self.assertEqual((people[0].name, people[0].email, people[0].phone), ("Ana", "ana@example.com", "555 0100"))

    def test_tab_and_duplicates(self):
        people = load_contacts("name\temail\nAna\tana@example.com\nAna B\tANA@example.com\n")
        self.assertEqual([p.name for p in people], ["Ana"])

    def test_bad_header(self):
        with self.assertRaises(BadFile):
            load_contacts("first,last\nA,B\n")


if __name__ == "__main__":
    unittest.main()
