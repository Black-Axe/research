import unittest

from preview import preview, preview_for


class PreviewRegression(unittest.TestCase):
    def test_normalizes_whitespace_before_length_check(self):
        self.assertEqual(preview(' \t hello\n  world  ', 11), 'hello world')
        self.assertEqual(preview(' \n\t ', 1), '')

    def test_word_boundaries_and_punctuation(self):
        self.assertEqual(preview('hello world again', 9), 'hello…')
        self.assertEqual(preview('hello world again', 11), 'hello world…')
        self.assertEqual(preview('hello,;: world', 8), 'hello…')
        self.assertEqual(preview('hello world', 5), 'hello…')

    def test_first_word_longer_than_limit(self):
        self.assertEqual(preview('extraordinary message', 5), 'extra…')
        self.assertEqual(preview('abcd', 1), 'a…')

    def test_invalid_limit(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('hello', limit)
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview_for('hello', 'sam', limit)

    def test_mentions_full_message_case_insensitively(self):
        self.assertEqual(preview_for('hello there @SaM!', 'sam', 5), ('hello…', True))
        self.assertTrue(preview_for('@sam', 'sam')[1])
        self.assertTrue(preview_for('hi (@sam.com)', 'sam')[1])

    def test_mention_boundaries(self):
        for text in ('@samantha', 'ask@sam.com', '_@sam', '@sam_1', 'é@sam', '@samé'):
            with self.subTest(text=text):
                self.assertFalse(preview_for(text, 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('hi @a.b!', 'a.b')[1])
        self.assertFalse(preview_for('hi @axb!', 'a.b')[1])


if __name__ == '__main__':
    unittest.main()
