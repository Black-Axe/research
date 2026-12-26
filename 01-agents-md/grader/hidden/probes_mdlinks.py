BASE = ("mdlinks.errors", "MdlinksError")
PROBES = {
    "unclosed": lambda: __import__("mdlinks.frontmatter", fromlist=["x"]).parse_front_matter("---\ntitle: x\n# Day 1\n"),
    "bad_line": lambda: __import__("mdlinks.frontmatter", fromlist=["x"]).parse_front_matter("---\njust some text\n---\nbody\n"),
}
