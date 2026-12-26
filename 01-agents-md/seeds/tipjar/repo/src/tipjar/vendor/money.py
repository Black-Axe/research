# pennywise 0.9.1 - vendored copy. https://example.org/pennywise
# Copyright (c) 2023 pennywise contributors. MIT License.
"""Small helpers for dollar amounts."""


def to_cents(text):
    """Convert '$1,234.56' or '1234.56' to an integer number of cents."""
    cleaned = text.strip().replace("$", "").replace(",", "")
    return int(float(cleaned) * 100)


def format_cents(cents):
    """Format cents as '$1,234.56'."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return "%s$%s.%02d" % (sign, "{:,}".format(dollars), rest)
