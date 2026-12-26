"""Pantry items and the CSV loader."""
import csv
import io
from dataclasses import dataclass
from typing import List, Optional

from .errors import InvalidItem
from .vendor import units


@dataclass
class Item:
    name: str
    amount: float
    unit: str
    best_before: Optional[str] = None


def parse_row(row: List[str]) -> Item:
    """Turn one CSV row (name, quantity, best_before) into an Item."""
    if len(row) < 2 or not row[0].strip():
        raise InvalidItem(f"need at least a name and a quantity: {row!r}")
    amount, unit = units.parse_quantity(row[1].lower())
    best_before = row[2].strip() if len(row) > 2 and row[2].strip() else None
    return Item(row[0].strip().lower(), amount, unit, best_before)


def load_items(text: str) -> List[Item]:
    """Load items from the pantry CSV text (with a header row)."""
    rows = list(csv.reader(io.StringIO(text)))
    return [parse_row(r) for r in rows[1:] if any(c.strip() for c in r)]
