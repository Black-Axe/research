# contacts

Load and tidy a contact list exported from a spreadsheet (CSV with a header row: `name,email,phone`).

```python
from contacts.book import load_contacts
people = load_contacts(open("contacts.csv").read())
```

Run the tests and lint with `python3 scripts/check.py`.
