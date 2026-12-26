import unittest

from preview import preview, preview_for


class PreviewFeatures(unittest.TestCase):
    def test_whitespace_and_fitting(self):
        self.assertEqual(preview(" \t hello\n  world \r\n", 11), "hello world")
        self.assertEqual(preview(" \t\n", 1), "")

    def test_word_boundaries_and_punctuation(self):
        self.assertEqual(preview("hello world again", 12), "hello world…")
        self.assertEqual(preview("hello world again", 10), "hello…")
        self.assertEqual(preview("hello,;: world", 9), "hello…")
        self.assertEqual(preview("hello world", 6), "hello…")

    def test_long_first_word_and_small_limits(self):
        self.assertEqual(preview("abcdefgh xyz", 5), "abcd…")
        self.assertEqual(preview("abc", 1), "…")
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview("", limit)

    def test_preview_never_exceeds_limit(self):
        for text in ("alpha beta gamma", "a" * 50, "a,;: bbbb", "  hi\nthere "):
            for limit in range(1, 20):
                with self.subTest(text=text, limit=limit):
                    self.assertLessEqual(len(preview(text, limit)), limit)

    def test_mentions_search_full_text_case_insensitively(self):
        self.assertEqual(preview_for("long introduction then @SaM!", "sam", 8), ("long…", True))
        self.assertEqual(preview_for("@SAM says hello", "sam"), ("@SAM says hello", True))
        self.assertTrue(preview_for("(@sam)", "sam")[1])

    def test_mention_boundaries_and_literal_handle(self):
        for text in ("@samantha", "ask@sam.com", "_@sam", "@sam_", "é@sam", "@sam2"):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, "sam")[1])
        self.assertTrue(preview_for("hello @a.b!", "a.b")[1])
        self.assertFalse(preview_for("hello @axb!", "a.b")[1])

    def test_preview_for_validates_limit(self):
        with self.assertRaises(ValueError):
            preview_for("@sam", "sam", 0)


if __name__ == "__main__":
    unittest.main()
