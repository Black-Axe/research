import re
def parse_amount(text):
    m = re.fullmatch(r"\s*\$?((?:\d{1,3}(?:,\d{3})+)|\d+)(?:\.(\d{1,2}))?\s*", text, re.ASCII)
    if not m: raise ValueError(f"not an amount: {text!r}")
    return int(m[1].replace(",", "")) * 100 + int((m[2] or "").ljust(2, "0") or 0)
def format_money(cents):
    return f"{'-' if cents < 0 else ''}${abs(cents)//100:,}.{abs(cents)%100:02}"
