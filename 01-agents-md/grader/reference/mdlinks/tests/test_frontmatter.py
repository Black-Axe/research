import unittest

from mdlinks.anchors import broken_links
from mdlinks.errors import BadFrontMatter
from mdlinks.frontmatter import parse_front_matter


class FrontMatterTest(unittest.TestCase):
    def test_example(self):
        meta, body = parse_front_matter("---\ntitle: Lisbon\ntags:\n  - food\n---\n# Day 1\n")
        self.assertEqual((meta, body), ({"title": "Lisbon", "tags": ["food"]}, "# Day 1\n"))

    def test_unclosed(self):
        with self.assertRaises(BadFrontMatter):
            parse_front_matter("---\ntitle: x\n")

    def test_accents(self):
        self.assertEqual(broken_links("## Café notes\n[m](#café-notes)\n"), [])


if __name__ == "__main__":
    unittest.main()
