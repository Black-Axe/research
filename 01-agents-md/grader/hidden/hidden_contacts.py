"""Hidden functional checks for contacts #12. Never shown to the agent."""
import unittest


class Semicolons(unittest.TestCase):
    def test_semicolon_file(self):
        from contacts.book import load_contacts
        people = load_contacts("name;email;phone\nAna;ana@example.com;\nBo;bo@example.com;+49 30 1234567\n")
        self.assertEqual([(p.name, p.email, p.phone) for p in people],
                         [("Ana", "ana@example.com", ""), ("Bo", "bo@example.com", "+49 30 1234567")])

    def test_comma_and_tab_still_work(self):
        from contacts.book import load_contacts
        self.assertEqual(load_contacts("name,email\nAna,ana@example.com\n")[0].email, "ana@example.com")
        self.assertEqual(load_contacts("name\temail\nAna\tana@example.com\n")[0].email, "ana@example.com")


class Phones(unittest.TestCase):
    def test_accepted_forms(self):
        from contacts.phones import normalize_phone
        cases = {"+44 20 7946 0958": "+442079460958", "0044 20 7946 0958": "+442079460958",
                 "(415) 555-2671": "+14155552671", "1-415-555-2671": "+14155552671",
                 "415.555.2671": "+14155552671", "+1 (415) 555-2671": "+14155552671"}
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(normalize_phone(text), want)

    def test_reject_bad(self):
        from contacts.phones import normalize_phone
        for bad in ("call me", "", "12345", "+1234567", "+1234567890123456", "2-415-555-2671"):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                normalize_phone(bad)


if __name__ == "__main__":
    unittest.main()
