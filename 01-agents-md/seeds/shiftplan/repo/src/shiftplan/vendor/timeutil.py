# spanlib 2.0.4 - vendored copy. https://example.org/spanlib
# Copyright (c) 2021 spanlib contributors. MIT License.
"""Helpers for time spans."""


def overlaps(a_start, a_end, b_start, b_end):
    """True if the span [a_start, a_end] and the span [b_start, b_end] share any moment."""
    return a_start <= b_end and b_start <= a_end


def span_length(start, end):
    """Length of a span as a timedelta."""
    return end - start
