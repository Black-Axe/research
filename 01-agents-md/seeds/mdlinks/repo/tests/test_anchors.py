import unittest

from mdlinks.anchors import anchors, broken_links


class AnchorsTest(unittest.TestCase):
    def test_anchors(self):
        self.assertEqual(anchors("# Hello, World!\n## Setup\n## Setup\n"), {"hello-world", "setup", "setup-1"})

    def test_broken_links(self):
        doc = "# Intro\nSee [setup](#setup) and [intro](#intro).\n"
        self.assertEqual(broken_links(doc), ["#setup"])

    def test_code_spans_ignored(self):
        self.assertEqual(broken_links("# A\n`[x](#nope)`\n"), [])


if __name__ == "__main__":
    unittest.main()
