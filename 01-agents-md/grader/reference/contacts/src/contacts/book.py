"""Loading a contact list."""
import csv
import io
from dataclasses import dataclass
from typing import List

from .errors import BadFile
from .vendor.csvsniff import sniff_delimiter

FIELDS = ("name", "email", "phone")


@dataclass
class Contact:
    name: str
    email: str
    phone: str = ""


def _delimiter(header: str) -> str:
    """Like the vendored sniffer, but also knows ';' (European Excel exports)."""
    if header.count(";") > max(header.count(","), header.count("\t")):
        return ";"
    return sniff_delimiter(header)


def load_contacts(text: str) -> List[Contact]:
    """Load contacts from CSV text with a header row; duplicates (same e-mail) are dropped."""
    lines = text.splitlines()
    if not lines:
        raise BadFile("empty file")
    reader = csv.DictReader(io.StringIO(text), delimiter=_delimiter(lines[0]))
    if not reader.fieldnames or "name" not in reader.fieldnames or "email" not in reader.fieldnames:
        raise BadFile(f"header must have name and email, got {reader.fieldnames!r}")
    seen = set()
    result = []
    for row in reader:
        email = (row.get("email") or "").strip()
        if not email or email.lower() in seen:
            continue
        seen.add(email.lower())
        result.append(Contact((row.get("name") or "").strip(), email, (row.get("phone") or "").strip()))
    return result
