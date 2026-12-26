import unittest

from preview import preview, preview_for


class PreviewRegressions(unittest.TestCase):
    def test_whitespace_and_exact_fit(self):
        self.assertEqual(preview('  hello\t\n world  ', 11), 'hello world')
        self.assertEqual(preview(' \n\t ', 1), '')

    def test_whole_words_and_boundary(self):
        self.assertEqual(preview('one two three', 8), 'one two…')
        self.assertEqual(preview('one two three', 7), 'one…')
        self.assertEqual(preview('first second', 6), 'first…')

    def test_punctuation_and_long_word(self):
        self.assertEqual(preview('hello, world!', 8), 'hello…')
        self.assertEqual(preview('abcdef next', 4), 'abc…')
        self.assertEqual(preview('abc;def next', 5), 'abc…')
        self.assertEqual(preview('anything', 1), '…')

    def test_invalid_limit(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('hi', limit)

    def test_mentions_full_message_and_boundaries(self):
        self.assertEqual(preview_for('hello everyone @SaM!', 'sam', 6), ('hello…', True))
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])
        self.assertTrue(preview_for('(@sam).', 'sam')[1])
        self.assertFalse(preview_for('é@sam', 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('@a.b', 'a.b')[1])
        self.assertFalse(preview_for('@axb', 'a.b')[1])


if __name__ == '__main__':
    unittest.main()
