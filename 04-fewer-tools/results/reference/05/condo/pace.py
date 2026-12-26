def status(goal, ledger, today):
    total = (goal.target_date - goal.start_date).days
    gone = min(max((today - goal.start_date).days, 0), total)
    expected = goal.start_cents + (goal.target_cents - goal.start_cents) * gone // total
    saved = goal.start_cents + ledger.total(today)
    diff = saved - expected
    state = "on pace" if abs(diff) * 100 <= goal.target_cents else "ahead" if diff > 0 else "behind"
    return {"saved": saved, "expected": expected, "diff": diff, "state": state}
