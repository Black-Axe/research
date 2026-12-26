"""Heading anchors and in-page links."""
import re
from typing import List, Set


_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
_LINK = re.compile(r"\[[^\]]*\]\(#([^)\s]+)\)")
_CODE_SPAN = re.compile(r"`[^`]*`")
_DROP = re.compile(r"[^\w\- ]")


def slugify(heading: str) -> str:
    """GitHub's anchor for a heading, keeping letters from any language."""
    return _DROP.sub("", heading.strip().lower()).replace(" ", "-")


def anchors(markdown: str) -> Set[str]:
    """The anchors GitHub would give each heading (duplicates get -1, -2, ...)."""
    seen: dict = {}
    result = set()
    for line in markdown.splitlines():
        m = _HEADING.match(line)
        if not m:
            continue
        slug = slugify(m.group(1))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        result.add(slug if n == 0 else f"{slug}-{n}")
    return result


def broken_links(markdown: str) -> List[str]:
    """In-page links ('#anchor') that point at no heading, in the order they appear."""
    known = anchors(markdown)
    text = _CODE_SPAN.sub("", markdown)
    return ["#" + a for a in _LINK.findall(text) if a not in known]
