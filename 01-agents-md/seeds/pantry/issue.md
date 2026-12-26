Issue #41: Show what's about to expire, and accept upper-case units

Two things from using pantry this week:

1. I want to see what to use up first. Please add a new module `pantry/expiry.py` with:
   - `parse_date(text)` that returns a `datetime.date`. Best-before dates in my CSV come in three shapes:
     `2026-03-04`, `04/03/2026` (day first, it's a UK supermarket) and `4 Mar 2026`. Anything else, including
     impossible dates like `31/02/2026`, should be rejected with an error.
   - `expiring(items, today, days)` that returns the items whose best-before date is between `today` and
     `today + days` (both ends included), soonest first. Items with no best-before date are skipped.
2. `load_items` crashes when a quantity has an upper-case unit, like `2 KG` or `500 G`. Those should load the same
   as `2 kg` and `500 g`.

Please add tests for the new code.
