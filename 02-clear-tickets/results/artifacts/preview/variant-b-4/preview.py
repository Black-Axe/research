"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return whitespace-normalized text shortened to fit in `limit` characters."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    available = limit - 1
    cut = text[:available]
    if available and text[available] != " ":
        boundary = cut.rfind(" ")
        if boundary != -1:
            cut = cut[:boundary]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions `me`."""
    shortened = preview(text, limit)
    pattern = r"(?<!\w)@" + re.escape(me) + r"(?!\w)"
    return shortened, bool(re.search(pattern, text, re.IGNORECASE))
