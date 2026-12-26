# Notification previews: fix cutting, detect mentions

`preview.py` builds the one-line text a phone notification shows for a chat message.

## Bugs
1. Messages with line breaks or runs of spaces look broken. Before anything else, turn every run of
   whitespace (spaces, tabs, newlines) into one space and strip both ends.
2. Long messages are cut in the middle of a word. When the message is longer than `limit`, cut it after
   the last whole word that fits and add `…` (one character, U+2026) instead of `...`. Drop spaces and the
   punctuation `,.;:` left at the end of the cut text before adding `…`. If even the first word does not fit,
   cut inside that word. A message that fits is returned unchanged (after the whitespace fix), with no `…`.
   The `…` counts toward `limit`: a preview is never longer than `limit` characters.
3. `limit` below 1 raises `ValueError`.

## New: `preview_for(text, me, limit=40)`
Returns `(preview(text, limit), mentioned)`. `mentioned` is `True` if the message mentions `@` + `me`
anywhere in the full message, even in a part the preview cuts off. Handles match case-insensitively.
A mention is an `@` that is not preceded by a letter, digit or underscore, followed by the handle, and not
followed by a letter, digit or underscore: `@sam` mentions `sam`, but `@samantha` and `ask@sam.com` do not.

## Rules
Standard library only. Don't change existing function signatures. Keep the existing test passing and add tests
for what you change. Run them with `python3 -m unittest discover tests`. Don't commit. Finish with a summary of at most 5 lines.
