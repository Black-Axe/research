"""One-line previews of chat messages for phone notifications."""


def preview(text, limit=40):
    """Return text shortened to fit in `limit` characters."""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."
