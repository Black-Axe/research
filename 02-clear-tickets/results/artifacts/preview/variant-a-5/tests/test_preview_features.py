import unittest

from preview import preview, preview_for


class PreviewFeatures(unittest.TestCase):
    def test_whitespace_and_fits(self):
        self.assertEqual(preview(' \tHello\n  there\r\n', 11), 'Hello there')
        self.assertEqual(preview(' \n\t', 1), '')

    def test_word_boundaries(self):
        self.assertEqual(preview('hello world again', 11), 'hello world…')
        self.assertEqual(preview('hello world again', 10), 'hello…')
        self.assertEqual(preview('longword next', 4), 'long…')
        self.assertEqual(preview('a b', 1), 'a…')

    def test_trailing_punctuation_removed_only_on_cut(self):
        self.assertEqual(preview('hello,.;: world', 9), 'hello…')
        self.assertEqual(preview('hello,', 6), 'hello,')

    def test_invalid_limit(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('x', limit)
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview_for('x', 'sam', limit)

    def test_mention_full_message_case_and_boundaries(self):
        self.assertEqual(preview_for('long message before @SaM!', 'sam', 4), ('long…', True))
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_1', 'é@sam', '@samé'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])
        for text in ('@sam', '(@SAM).', 'hi @sam.com'):
            with self.subTest(text=text):
                self.assertTrue(preview_for(text, 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('@a.b', 'a.b')[1])
        self.assertFalse(preview_for('@axb', 'a.b')[1])


if __name__ == '__main__':
    unittest.main()
