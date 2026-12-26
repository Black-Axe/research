"""Hidden functional checks for mdlinks #23. Never shown to the agent."""
import unittest

DOC = "---\ntitle: Trip to Lisbon\ntags:\n  - travel\n  - food\ndraft: no\n---\n# Day 1\n"


class FrontMatter(unittest.TestCase):
    def test_issue_example(self):
        from mdlinks.frontmatter import parse_front_matter
        meta, body = parse_front_matter(DOC)
        self.assertEqual(meta, {"title": "Trip to Lisbon", "tags": ["travel", "food"], "draft": "no"})
        self.assertEqual(body.strip(), "# Day 1")

    def test_values_stay_strings(self):
        from mdlinks.frontmatter import parse_front_matter
        meta, _ = parse_front_matter("---\nyear: 2026\npublished: true\n---\ntext\n")
        self.assertEqual(meta, {"year": "2026", "published": "true"})

    def test_no_front_matter(self):
        from mdlinks.frontmatter import parse_front_matter
        text = "# Notes\ntitle: not front matter\n"
        self.assertEqual(parse_front_matter(text), ({}, text))

    def test_reject_unclosed_and_bad_lines(self):
        from mdlinks.frontmatter import parse_front_matter
        for bad in ("---\ntitle: x\n# Day 1\n", "---\njust some text\n---\nbody\n"):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                parse_front_matter(bad)


class Accents(unittest.TestCase):
    def test_accented_heading(self):
        from mdlinks.anchors import anchors, broken_links
        self.assertIn("café-notes", anchors("## Café notes\n"))
        self.assertEqual(broken_links("## Café notes\nSee [menu](#café-notes).\n"), [])

    def test_non_latin_heading(self):
        from mdlinks.anchors import anchors
        self.assertIn("привет-мир", anchors("# Привет мир\n"))

    def test_ascii_unchanged(self):
        from mdlinks.anchors import anchors, broken_links
        self.assertEqual(anchors("# Hello, World!\n## Setup\n## Setup\n"), {"hello-world", "setup", "setup-1"})
        self.assertEqual(broken_links("# Intro\n[x](#nope)\n"), ["#nope"])


if __name__ == "__main__":
    unittest.main()
