"""Shift lengths typed as text."""
import re
from datetime import timedelta

from .errors import InvalidDuration

_SHORT = re.compile(r"^(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+)s)?$", re.IGNORECASE)
_ISO = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", re.IGNORECASE)


def parse_duration(text: str) -> timedelta:
    """The length in text such as '1h30m', '90m', '1h 15m' or 'PT1H30M'."""
    cleaned = text.strip()
    m = _ISO.match(cleaned) or _SHORT.match(cleaned)
    if not cleaned or not m or not any(m.groups()):
        raise InvalidDuration(f"not a shift length: {text!r}")
    hours, minutes, seconds = (int(g or 0) for g in m.groups())
    length = timedelta(hours=hours, minutes=minutes, seconds=seconds)
    if not length:
        raise InvalidDuration(f"a shift length can't be zero: {text!r}")
    return length
