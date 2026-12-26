import unittest

from preview import preview, preview_for


class PreviewRegressionTests(unittest.TestCase):
    def test_whitespace_normalized_before_length_check(self):
        self.assertEqual(preview(" \t hello\n  world \r\n", 11), "hello world")
        self.assertEqual(preview("\n\t ", 1), "")

    def test_whole_words_and_exact_boundary(self):
        self.assertEqual(preview("one two three", 9), "one two…")
        self.assertEqual(preview("one two three", 7), "one two…")
        self.assertEqual(preview("one two", 7), "one two")

    def test_long_first_word_and_trailing_punctuation(self):
        self.assertEqual(preview("extraordinary word", 5), "extra…")
        self.assertEqual(preview("hello,.;: world", 9), "hello…")
        self.assertEqual(preview("hi, there", 4), "hi…")

    def test_invalid_limit(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview("", limit)

    def test_mentions_full_text_and_case(self):
        self.assertEqual(preview_for("hello there @SaM!", "sam", 5), ("hello…", True))
        self.assertEqual(preview_for("@sam", "SAM"), ("@sam", True))

    def test_mention_boundaries(self):
        for text in ("@samantha", "ask@sam.com", "_@sam", "@sam_", "@sam2", "é@sam"):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, "sam")[1])
        self.assertTrue(preview_for("(@sam.com)", "sam")[1])

    def test_handle_is_literal_and_limit_is_validated(self):
        self.assertFalse(preview_for("@sXm", "s.m")[1])
        self.assertTrue(preview_for("@s.m", "s.m")[1])
        with self.assertRaises(ValueError):
            preview_for("@sam", "sam", 0)


if __name__ == "__main__":
    unittest.main()
