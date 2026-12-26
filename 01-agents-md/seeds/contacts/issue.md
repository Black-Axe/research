Issue #12: Semicolon exports don't load, and phone numbers in one format

1. Excel in Germany and France exports CSV with `;` between columns. Those files fail to load:
   `load_contacts("name;email;phone\nAna;ana@example.com;\n")` raises `BadFile` about the header. Semicolon files
   should load just like comma and tab files.
2. Please add a new module `contacts/phones.py` with `normalize_phone(text)` that returns the number in E.164 form
   (`+` and digits only). Rules:
   - spaces, dashes, dots and brackets are ignored: `+44 20 7946 0958` -> `+442079460958`;
   - a leading `00` means the same as `+`: `0044 20 7946 0958` -> `+442079460958`;
   - numbers without a country code are US numbers: `(415) 555-2671` -> `+14155552671`, and
     `1-415-555-2671` -> `+14155552671`. Without a `+` or `00`, only 10 digits, or 11 digits starting with `1`,
     are valid;
   - anything else (letters, empty text, fewer than 8 or more than 15 digits after the `+`) should be rejected
     with an error.

Please add tests for the new code.
