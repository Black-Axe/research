import unittest

from tipjar import cli


class CliTest(unittest.TestCase):
    def test_help_mentions_currency_flag(self):
        self.assertIn("--currency", cli.HELP)


if __name__ == "__main__":
    unittest.main()
