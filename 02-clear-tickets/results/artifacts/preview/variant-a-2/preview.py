"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return a normalized, word-aware preview, with an ellipsis if cut."""
    if limit < 1:
        raise ValueError("limit must be at least 1")

    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    cut = text[:limit]
    # If the next character is a space, the cut already ends at a word boundary.
    if text[limit] != " ":
        boundary = cut.rfind(" ")
        if boundary != -1:
            cut = cut[:boundary]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions `me`."""
    result = preview(text, limit)
    pattern = r"(?<!\w)@" + re.escape(me) + r"(?!\w)"
    return result, bool(re.search(pattern, text, re.IGNORECASE))
