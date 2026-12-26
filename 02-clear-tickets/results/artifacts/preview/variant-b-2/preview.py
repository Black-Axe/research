"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return normalized text shortened to fit in `limit` characters."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    budget = limit - 1  # Reserve one character for the ellipsis.
    words = list(re.finditer(r"\S+", text))
    fitting_ends = [word.end() for word in words if word.end() <= budget]
    cut = text[:fitting_ends[-1]] if fitting_ends else text[:budget]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions `me`."""
    shortened = preview(text, limit)
    pattern = r"(?<!\w)@" + re.escape(me) + r"(?!\w)"
    return shortened, bool(re.search(pattern, text, re.IGNORECASE))
