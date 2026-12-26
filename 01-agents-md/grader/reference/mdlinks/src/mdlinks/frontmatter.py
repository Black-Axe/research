"""Front matter: the metadata block between two '---' lines at the top of a note."""
import re
from typing import Dict, List, Tuple, Union

from .errors import BadFrontMatter

_KEY = re.compile(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$")
_ITEM = re.compile(r"^\s+-\s+(.*)$")


def parse_front_matter(text: str) -> Tuple[Dict[str, Union[str, List[str]]], str]:
    """(meta, body): the front matter as a dict, and the rest of the document."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return {}, text
    meta: Dict[str, Union[str, List[str]]] = {}
    current = None
    for n, line in enumerate(lines[1:], 1):
        stripped = line.rstrip("\r\n")
        if stripped == "---":
            return meta, "".join(lines[n + 1:])
        if not stripped.strip():
            continue
        item = _ITEM.match(stripped)
        if item and current is not None:
            meta[current].append(item.group(1).strip())
            continue
        key = _KEY.match(stripped)
        if not key:
            raise BadFrontMatter(f"line {n + 1} is not 'key: value': {stripped!r}")
        if key.group(2) is None or not key.group(2).strip():
            meta[key.group(1)] = []
            current = key.group(1)
        else:
            meta[key.group(1)] = key.group(2).strip()
            current = None
    raise BadFrontMatter("front matter is never closed with '---'")
