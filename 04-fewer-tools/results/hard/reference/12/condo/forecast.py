from datetime import date, timedelta
from .report import monthly
def projected_date(goal, ledger, today):
    remaining = goal.target_cents - goal.start_cents - ledger.total(today)
    if remaining <= 0: return today
    end = today.replace(day=1) - timedelta(days=1)
    y, m = today.year, today.month - 3
    if m < 1: y, m = y - 1, m + 12
    avg = sum(c for _, c in monthly(ledger, date(y, m, 1), end)) // 3
    if avg <= 0: return None
    total = today.month - 1 + -(-remaining // avg)
    return date(today.year + total // 12, total % 12 + 1, 1)
