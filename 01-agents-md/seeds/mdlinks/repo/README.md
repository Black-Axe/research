# mdlinks

Find broken in-page links (`[text](#some-heading)`) in Markdown notes, the way GitHub renders heading anchors.

```python
from mdlinks.anchors import broken_links
broken_links(open("notes.md").read())   # ['#no-such-heading']
```

Run the tests and lint with `python3 scripts/check.py`.
