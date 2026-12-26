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
    # If the next character is a space, the last word fits exactly. Otherwise,
    # discard the unfinished word when at least one whole word precedes it.
    if available < len(text) and text[available] != " " and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "…"


def preview_for(text, me, limit=40):
    """Return the preview and whether the full message mentions `me`."""
    shortened = preview(text, limit)
    mentioned = bool(me and re.search(r"(?<!\w)@" + re.escape(me) + r"(?!\w)", text, re.IGNORECASE))
    return shortened, mentioned
