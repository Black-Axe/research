"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return whitespace-normalized text shortened to fit in `limit` characters."""
    if limit < 1:
        raise ValueError("limit must be at least 1")

    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    budget = limit - 1
    cut = text[:budget]
    # If the next character is not a space, the last word in the prefix
    # continues beyond the available space. Prefer the preceding whole word.
    if budget and text[budget] != " ":
        boundary = cut.rfind(" ")
        if boundary != -1:
            cut = cut[:boundary]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions the handle."""
    mentioned = re.search(r"(?<!\w)@" + re.escape(me) + r"(?!\w)", text, re.IGNORECASE) is not None
    return preview(text, limit), mentioned
