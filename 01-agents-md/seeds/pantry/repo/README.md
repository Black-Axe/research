# pantry

Keep track of what's in the kitchen and what to use up first. Items live in a small CSV file:

```
name,quantity,best_before
oats,500 g,2027-01-10
milk,1 l,2026-12-20
```

```python
from pantry.items import load_items
items = load_items(open("pantry.csv").read())
```

Run the tests and lint with `python3 scripts/check.py`.
