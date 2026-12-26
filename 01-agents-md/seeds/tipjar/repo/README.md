# tipjar

Split a restaurant bill between friends, to the cent.

```python
from tipjar.split import split_bill
split_bill("$90.00", 4)   # [2250, 2250, 2250, 2250]  (cents)
```

From the command line: `python3 -m tipjar.cli 90.00 4`.

Run the tests and lint with `python3 scripts/check.py`.
