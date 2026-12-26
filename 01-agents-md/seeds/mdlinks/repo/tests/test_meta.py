import unittest

import mdlinks


class MetaTest(unittest.TestCase):
    def test_supported_extensions(self):
        self.assertEqual(mdlinks.SUPPORTED_EXTENSIONS, (".md",))


if __name__ == "__main__":
    unittest.main()
