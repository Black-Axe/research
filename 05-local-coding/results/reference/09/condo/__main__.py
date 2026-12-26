import argparse, sys
from datetime import date
from . import storage
from .goal import Goal
from .money import parse_amount, format_money
from .pace import status
def main():
    ap = argparse.ArgumentParser(prog="condo"); ap.add_argument("--data", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("date"); a.add_argument("amount"); a.add_argument("--note", default="")
    g = sub.add_parser("goal"); g.add_argument("target"); g.add_argument("date"); g.add_argument("--start-date", required=True); g.add_argument("--start", default="0")
    s = sub.add_parser("status"); s.add_argument("--today")
    x = ap.parse_args()
    try:
        ledger = storage.load(x.data)
        if x.cmd == "add":
            d = ledger.add(date.fromisoformat(x.date), parse_amount(x.amount), x.note); storage.save(x.data, ledger)
            print(f"Added {format_money(d.cents)} on {d.date}")
        elif x.cmd == "goal":
            goal = Goal(parse_amount(x.target), date.fromisoformat(x.date), date.fromisoformat(x.start_date), parse_amount(x.start))
            storage.save_goal(x.data, goal); print(f"Goal {format_money(goal.target_cents)} by {goal.target_date}")
        else:
            goal = storage.load_goal(x.data)
            if goal is None: raise ValueError("no goal set")
            r = status(goal, ledger, date.fromisoformat(x.today) if x.today else date.today())
            print(f"Saved {format_money(r['saved'])} of {format_money(goal.target_cents)} ({r['state']})")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(2)
main()
