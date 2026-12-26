"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return whitespace-normalized text shortened to fit in `limit`."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    available = limit - 1
    cut = text[:available]
    # A word ending exactly at the boundary fits; otherwise back up to the
    # previous word, unless the first word itself is too long.
    if available and text[available] != " ":
        boundary = cut.rfind(" ")
        if boundary != -1:
            cut = cut[:boundary]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions `me`."""
    mentioned = re.search(r"(?<!\w)@" + re.escape(me) + r"(?!\w)", text, re.IGNORECASE) is not None
    return preview(text, limit), mentioned
