import unittest

from preview import preview, preview_for


class PreviewRegression(unittest.TestCase):
    def test_whitespace_normalization_and_exact_fit(self):
        self.assertEqual(preview(' \tHello\n  world  ', 11), 'Hello world')
        self.assertEqual(preview(' \t\n', 1), '')

    def test_whole_words_and_punctuation(self):
        self.assertEqual(preview('hello world again', 12), 'hello world…')
        self.assertEqual(preview('hello world again', 10), 'hello…')
        self.assertEqual(preview('hello,.;: world', 10), 'hello…')
        self.assertEqual(preview('hello world', 6), 'hello…')

    def test_long_first_word_and_small_limits(self):
        self.assertEqual(preview('abcdefgh ij', 5), 'abcd…')
        self.assertEqual(preview('abc', 1), '…')
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('anything', limit)

    def test_full_message_mentions_and_boundaries(self):
        self.assertEqual(preview_for('hello there @SaM!', 'sam', 6), ('hello…', True))
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])
        for text in ('@sam', '(@SAM).', 'hi @sam.com'):
            with self.subTest(text=text):
                self.assertTrue(preview_for(text, 'sam')[1])

    def test_handle_is_literal_and_unicode_boundaries(self):
        self.assertTrue(preview_for('hello @a.b!', 'a.b')[1])
        self.assertFalse(preview_for('hello @axb!', 'a.b')[1])
        self.assertFalse(preview_for('é@sam', 'sam')[1])
        self.assertFalse(preview_for('@samé', 'sam')[1])

    def test_preview_length_invariant(self):
        for text in ('one two three', 'longfirstword and another', ' ,.;: next'):
            for limit in range(1, len(text) + 3):
                with self.subTest(text=text, limit=limit):
                    self.assertLessEqual(len(preview(text, limit)), limit)


if __name__ == '__main__':
    unittest.main()
