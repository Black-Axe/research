Create `condo/money.py`.
- `parse_amount(text) -> int` cents. Accepts "1234", "1,234.5", "$1,234.50", with surrounding spaces. At most two
  decimals. Commas, if used, must group thousands correctly. Anything else (empty, negative, "12.345", "1,23") raises ValueError.
- `format_money(cents) -> str`: 123450 -> "$1,234.50", -5 -> "-$0.05".
