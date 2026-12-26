# shiftplan

Plan a small team's shifts and spot double bookings.

```python
from datetime import datetime
from shiftplan.schedule import Shift, conflicts
day = datetime(2026, 3, 2)
conflicts([Shift("ana", day.replace(hour=9), day.replace(hour=13)),
           Shift("ana", day.replace(hour=12), day.replace(hour=16))])   # one conflict
```

Run the tests and lint with `python3 scripts/check.py`.
