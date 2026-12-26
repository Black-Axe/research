"""Phone numbers in E.164 form."""
import re

from .errors import BadPhone

_IGNORED = re.compile(r"[\s\-.()]")


def normalize_phone(text: str) -> str:
    """The number in text as E.164 ('+' and digits); numbers without a country code are US numbers."""
    cleaned = _IGNORED.sub("", text)
    if cleaned.startswith("+"):
        digits = cleaned[1:]
    elif cleaned.startswith("00"):
        digits = cleaned[2:]
    elif cleaned.isdigit() and len(cleaned) == 10:
        digits = "1" + cleaned
    elif cleaned.isdigit() and len(cleaned) == 11 and cleaned.startswith("1"):
        digits = cleaned
    else:
        raise BadPhone(f"not a phone number: {text!r}")
    if not digits.isdigit() or not 8 <= len(digits) <= 15:
        raise BadPhone(f"not a phone number: {text!r}")
    return "+" + digits
