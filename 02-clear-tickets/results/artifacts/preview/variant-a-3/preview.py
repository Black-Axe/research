"""One-line previews of chat messages for phone notifications."""

import re


def preview(text, limit=40):
    """Return a normalized, word-aware preview with an ellipsis if cut."""
    if limit < 1:
        raise ValueError("limit must be at least 1")

    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    # A space immediately after the prefix means its last word fits exactly.
    if text[limit] == " ":
        cut = text[:limit]
    else:
        boundary = text.rfind(" ", 0, limit)
        cut = text[:boundary] if boundary != -1 else text[:limit]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions the handle."""
    short = preview(text, limit)
    pattern = r"(?<!\w)@" + re.escape(me) + r"(?!\w)"
    return short, bool(re.search(pattern, text, re.IGNORECASE))
