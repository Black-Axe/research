import unittest

from preview import preview, preview_for


class PreviewRegressionTests(unittest.TestCase):
    def test_whitespace_is_normalized_before_length_check(self):
        self.assertEqual(preview('  hello\t\n  world  ', 11), 'hello world')
        self.assertEqual(preview(' \t\n ', 1), '')
        self.assertEqual(preview('one\n   two three', 7), 'one two…')

    def test_word_boundaries_and_punctuation(self):
        self.assertEqual(preview('hello world again', 11), 'hello world…')
        self.assertEqual(preview('hello world again', 10), 'hello…')
        self.assertEqual(preview('hello,.;: world', 9), 'hello…')
        self.assertEqual(preview('superlongword next', 5), 'super…')
        self.assertEqual(preview('abc def', 3), 'abc…')
        self.assertEqual(preview('abc def', 7), 'abc def')

    def test_invalid_limits(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview('', limit)
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                preview_for('hello @sam', 'sam', limit)

    def test_mentions_use_full_message_and_ignore_case(self):
        self.assertEqual(preview_for('hello there @SaM!', 'sam', 5), ('hello…', True))
        self.assertEqual(preview_for('@sam', 'sam'), ('@sam', True))
        self.assertTrue(preview_for('(@sam)', 'sam')[1])

    def test_mention_boundaries(self):
        for message in ('@samantha', 'ask@sam.com', '_@sam', '2@sam', '@sam_2', '@sam9', 'é@sam', '@samé'):
            with self.subTest(message=message):
                self.assertFalse(preview_for(message, 'sam')[1])
        self.assertTrue(preview_for('ask @sam.com', 'sam')[1])

    def test_handle_is_literal(self):
        self.assertTrue(preview_for('hello @a.b', 'a.b')[1])
        self.assertFalse(preview_for('hello @axb', 'a.b')[1])


if __name__ == '__main__':
    unittest.main()
