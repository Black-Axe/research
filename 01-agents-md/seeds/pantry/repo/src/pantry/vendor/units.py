# tinyunits 1.2.0 - vendored copy. https://example.org/tinyunits
# Copyright (c) 2024 tinyunits contributors. MIT License.
"""Parse quantities like '500 g' or '1.5 l' into (amount, unit)."""
import re

UNITS = {
    "g": "g", "kg": "kg", "mg": "mg",
    "l": "l", "ml": "ml",
    "pcs": "pcs", "pc": "pcs",
    "tbsp": "tbsp", "tsp": "tsp",
}

_QTY = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([A-Za-z]+)\s*$")


def parse_quantity(text):
    """Return (amount, unit) for text such as '500 g'."""
    m = _QTY.match(text)
    if not m:
        raise ValueError("not a quantity: %r" % (text,))
    return float(m.group(1)), UNITS[m.group(2)]
