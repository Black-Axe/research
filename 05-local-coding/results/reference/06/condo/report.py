def monthly(ledger, start, end):
    if end < start: return []
    out, y, m = {}, start.year, start.month
    while (y, m) <= (end.year, end.month):
        out[f"{y:04}-{m:02}"] = 0
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for d in ledger.deposits():
        if start <= d.date <= end: out[d.date.strftime("%Y-%m")] += d.cents
    return list(out.items())
