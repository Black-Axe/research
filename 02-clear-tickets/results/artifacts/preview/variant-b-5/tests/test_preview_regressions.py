import unittest

from preview import preview, preview_for


class PreviewRegressions(unittest.TestCase):
    def test_normalizes_whitespace_before_length_check(self):
        self.assertEqual(preview('  hello\t \nworld  ', 11), 'hello world')
        self.assertEqual(preview(' \n\t ', 1), '')

    def test_word_boundaries_and_punctuation(self):
        self.assertEqual(preview('hello world again', 10), 'hello…')
        self.assertEqual(preview('hello world again', 12), 'hello world…')
        self.assertEqual(preview('hello,.;: world', 10), 'hello…')
        self.assertEqual(preview('hello world', 11), 'hello world')

    def test_long_first_word_and_small_limits(self):
        self.assertEqual(preview('extraordinary word', 5), 'extr…')
        self.assertEqual(preview('abc', 1), '…')
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('abc', limit)
        for limit in range(1, 20):
            self.assertLessEqual(len(preview('a long message with several words', limit)), limit)

    def test_mentions_full_message_case_and_boundaries(self):
        self.assertEqual(preview_for('hello there @SAM!', 'sam', 6), ('hello…', True))
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_', '@sam2'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])
        for text in ('@sam', 'hi (@Sam).', 'hi\n@sam'):
            with self.subTest(text=text):
                self.assertTrue(preview_for(text, 'sam')[1])

    def test_handle_is_literal_and_unicode_boundaries(self):
        self.assertTrue(preview_for('@a.b', 'a.b')[1])
        self.assertFalse(preview_for('@axb', 'a.b')[1])
        self.assertFalse(preview_for('é@sam', 'sam')[1])
        self.assertFalse(preview_for('@samé', 'sam')[1])
