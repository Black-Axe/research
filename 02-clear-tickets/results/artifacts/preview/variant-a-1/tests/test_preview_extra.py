import unittest

from preview import preview, preview_for


class PreviewBehavior(unittest.TestCase):
    def test_whitespace_is_normalized_before_length_check(self):
        self.assertEqual(preview('  hello\t\n  world  ', 11), 'hello world')
        self.assertEqual(preview(' \t\n ', 1), '')

    def test_whole_words_and_exact_boundary(self):
        self.assertEqual(preview('one two three', 9), 'one two…')
        self.assertEqual(preview('one two three', 7), 'one two…')
        self.assertEqual(preview('one two three', 8), 'one two…')

    def test_long_first_word_and_trailing_punctuation(self):
        self.assertEqual(preview('abcdefgh', 3), 'abc…')
        self.assertEqual(preview('hello,.;: world', 9), 'hello…')
        self.assertEqual(preview('hello, world', 6), 'hello…')

    def test_limit_validation(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('', limit)

    def test_mention_detects_full_message_and_ignores_case(self):
        self.assertEqual(preview_for('hello there @SAM!', 'sam', 5), ('hello…', True))
        self.assertEqual(preview_for('@sam', 'SAM'), ('@sam', True))

    def test_mention_boundaries(self):
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_2', 'é@sam', '@samé'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])
        self.assertTrue(preview_for('(@sam), hi', 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('@a.b', 'a.b')[1])
        self.assertFalse(preview_for('@axb', 'a.b')[1])

    def test_preview_for_validates_limit(self):
        with self.assertRaises(ValueError):
            preview_for('@sam', 'sam', 0)
