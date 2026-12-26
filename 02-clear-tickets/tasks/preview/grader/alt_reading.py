# Alternative reading of variant A (the … is added after up to `limit` characters).
# selfcheck.py checks that this fails exactly the clarified checks in task.json.
import re
def preview(text, limit=40):
    if limit < 1: raise ValueError("limit must be at least 1")
    t = " ".join(text.split())
    if len(t) <= limit: return t
    room = limit
    body = t[:room]
    if t[room] != " ":
        sp = body.rfind(" ")
        if sp > 0: body = body[:sp]
    return body.rstrip(" ,.;:") + "…"
def preview_for(text, me, limit=40):
    pat = r"(?<!\w)@" + re.escape(me) + r"(?!\w)"
    return preview(text, limit), re.search(pat, text, re.IGNORECASE) is not None
