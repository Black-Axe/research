Issue #23: Front matter support, and accented headings are reported as broken

1. My notes start with a front matter block. Please add a new module `mdlinks/frontmatter.py` with
   `parse_front_matter(text)` that returns `(meta, body)`:

   ```
   ---
   title: Trip to Lisbon
   tags:
     - travel
     - food
   draft: no
   ---
   # Day 1
   ```

   gives `meta == {"title": "Trip to Lisbon", "tags": ["travel", "food"], "draft": "no"}` and `body` is
   everything after the closing `---` line. Values are plain strings (no type guessing); a key followed by indented
   `- item` lines is a list. A document that doesn't start with a `---` line has no front matter: return `({}, text)`.
   A front matter block that is never closed, or a line in it that isn't `key: value`, `key:` or `- item`, should be
   rejected with an error.
2. Links to headings with accents are reported as broken. `## Café notes` gets the anchor `#café-notes` on GitHub,
   but `broken_links` says `[menu](#café-notes)` is broken. Letters with accents (and other non-English letters)
   should stay in the anchor, lower-cased, like GitHub does.

Please add tests for the new code.
