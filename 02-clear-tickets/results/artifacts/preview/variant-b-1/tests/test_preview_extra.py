import unittest

from preview import preview, preview_for


class PreviewRegressionTests(unittest.TestCase):
    def test_whitespace_normalization_and_fit(self):
        self.assertEqual(preview(' \thello\n  world  ', 11), 'hello world')
        self.assertEqual(preview(' \n\t', 1), '')

    def test_word_boundaries_and_punctuation(self):
        self.assertEqual(preview('hello world again', 12), 'hello world…')
        self.assertEqual(preview('hello, world again', 9), 'hello…')
        self.assertEqual(preview('hello world', 7), 'hello…')
        self.assertEqual(preview('hello, next', 7), 'hello…')

    def test_long_first_word_and_tiny_limit(self):
        self.assertEqual(preview('superlong word', 5), 'supe…')
        self.assertEqual(preview('hello', 1), '…')
        self.assertEqual(preview('x', 1), 'x')
        for limit in range(1, 20):
            self.assertLessEqual(len(preview('first second third fourth', limit)), limit)

    def test_invalid_limit(self):
        for limit in (0, -1):
            with self.assertRaises(ValueError):
                preview('', limit)

    def test_mentions_use_full_text_and_case_insensitive(self):
        self.assertEqual(preview_for('hello there @SaM!', 'sam', 6), ('hello…', True))
        self.assertFalse(preview_for('hello @samantha', 'sam')[1])
        self.assertFalse(preview_for('ask@sam.com', 'sam')[1])
        self.assertFalse(preview_for('_@sam @sam_ 7@sam @sam7', 'sam')[1])
        self.assertTrue(preview_for('(@sam),', 'sam')[1])
        self.assertFalse(preview_for('é@sam @samé', 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('hello @a.b!', 'a.b')[1])
        self.assertFalse(preview_for('hello @axb!', 'a.b')[1])


if __name__ == '__main__':
    unittest.main()
