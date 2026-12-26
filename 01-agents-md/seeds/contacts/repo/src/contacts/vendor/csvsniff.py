# csvsniff 0.4.2 - vendored copy. https://example.org/csvsniff
# Copyright (c) 2023 csvsniff contributors. MIT License.
"""Guess the delimiter of a CSV header line."""

CANDIDATES = (",", "\t")


def sniff_delimiter(header_line):
    """Return the most frequent candidate delimiter in the header line (',' if none)."""
    best = max(CANDIDATES, key=header_line.count)
    return best if header_line.count(best) else ","
