# Alternative reading of variant A (banker's rounding; extra cents go to the last shares).
# selfcheck.py checks that this fails exactly the clarified checks in task.json.
import csv, re
from decimal import Decimal, ROUND_HALF_EVEN
CENT = Decimal("0.01")
_NUM = re.compile(r"\d{1,3}(,\d{3})+(\.\d*)?|\d+(\.\d*)?|\.\d+")
def parse_amount(text):
    s, neg = text.strip(), False
    if s.startswith("(") and s.endswith(")"): neg, s = True, s[1:-1].strip()
    elif s.startswith("-"): neg, s = True, s[1:].strip()
    if s.startswith("$"): s = s[1:].strip()
    if not _NUM.fullmatch(s): raise ValueError(f"bad amount: {text!r}")
    v = Decimal(s.replace(",", "")).quantize(CENT, ROUND_HALF_EVEN)
    return -v if neg else v
def totals(path):
    out = {}
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            cat = (row.get("category") or "").strip().lower()
            if not cat: continue
            try: amt = parse_amount(row.get("amount") or "")
            except ValueError: raise ValueError(f"line {r.line_num}: bad amount {row.get('amount')!r}")
            out[cat] = out.get(cat, Decimal("0.00")) + amt
    return out
def split(amount, n):
    if n < 1: raise ValueError("n must be at least 1")
    cents = int((Decimal(amount) * 100).to_integral_value(ROUND_HALF_EVEN))
    sign = -1 if cents < 0 else 1
    q, r = divmod(abs(cents), n)
    return [Decimal(sign * (q + (i >= n - r))) * CENT for i in range(n)]
