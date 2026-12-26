"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Normalize whitespace and shorten text at a word boundary when needed."""
    if limit < 1:
        raise ValueError("limit must be at least 1")

    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    cut = text[:limit]
    # If the next character is a space, the last word already fits whole.
    if text[limit] != " ":
        boundary = cut.rfind(" ")
        if boundary != -1:
            cut = cut[:boundary]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions the handle."""
    mentioned = bool(re.search(r"(?<!\w)@" + re.escape(me) + r"(?!\w)", text, re.IGNORECASE))
    return preview(text, limit), mentioned
