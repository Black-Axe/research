import argparse, json, sys
from datetime import date
from pathlib import Path
from . import storage, history
from .forecast import projected_date
from .goal import required_monthly
from .importer import import_csv
from .goal import Goal
from .recurring import apply_rule
from .split import allocate
from .money import parse_amount, format_money
from .pace import status
def main():
    ap = argparse.ArgumentParser(prog="condo"); ap.add_argument("--data", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("date"); a.add_argument("amount"); a.add_argument("--note", default="")
    g = sub.add_parser("goal"); g.add_argument("target"); g.add_argument("date"); g.add_argument("--start-date", required=True); g.add_argument("--start", default="0")
    s = sub.add_parser("status"); s.add_argument("--today")
    r2 = sub.add_parser("report"); r2.add_argument("--today"); r2.add_argument("--json", action="store_true")
    i = sub.add_parser("import"); i.add_argument("file")
    rc = sub.add_parser("recur"); rc.add_argument("first"); rc.add_argument("amount"); rc.add_argument("--until", required=True); rc.add_argument("--note", default="")
    w = sub.add_parser("withdraw"); w.add_argument("date"); w.add_argument("amount"); w.add_argument("--note", default="")
    sub.add_parser("undo")
    sp = sub.add_parser("split"); sp.add_argument("parts", nargs="+")
    sub.add_parser("list"); rm = sub.add_parser("remove"); rm.add_argument("id", type=int)
    x = ap.parse_args()
    try:
        if x.cmd == "undo":
            history.undo(x.data); print("Undone"); return
        before = history.snapshot(x.data)
        ledger = storage.load(x.data)
        if x.cmd == "add":
            d = ledger.add(date.fromisoformat(x.date), parse_amount(x.amount), x.note); storage.save(x.data, ledger)
            print(f"Added {format_money(d.cents)} on {d.date}")
        elif x.cmd == "list":
            for d in ledger.deposits(): print(f"{d.id} {d.date} {format_money(d.cents)} {d.note}".rstrip())
        elif x.cmd == "remove":
            ledger.remove(x.id); storage.save(x.data, ledger); print(f"Removed {x.id}")
        elif x.cmd == "split":
            weights = {}
            for part in x.parts:
                name, eq, w = part.partition("=")
                if not name or not eq or name in weights: raise ValueError(f"bad part: {part}")
                weights[name] = int(w)
            for name, cents in sorted(allocate(ledger.total(), weights).items()): print(f"{name}: {format_money(cents)}")
        elif x.cmd == "withdraw":
            d = ledger.withdraw(date.fromisoformat(x.date), parse_amount(x.amount), x.note); storage.save(x.data, ledger)
            print(f"Withdrew {format_money(-d.cents)} on {d.date}")
        elif x.cmd == "recur":
            n = apply_rule(ledger, date.fromisoformat(x.first), parse_amount(x.amount), date.fromisoformat(x.until), x.note); storage.save(x.data, ledger)
            print(f"Added {n}")
        elif x.cmd == "goal":
            goal = Goal(parse_amount(x.target), date.fromisoformat(x.date), date.fromisoformat(x.start_date), parse_amount(x.start))
            storage.save_goal(x.data, goal); print(f"Goal {format_money(goal.target_cents)} by {goal.target_date}")
        elif x.cmd == "import":
            added, skipped = import_csv(ledger, Path(x.file).read_text()); storage.save(x.data, ledger)
            print(f"Imported {added}, skipped {skipped}")
        else:
            goal = storage.load_goal(x.data)
            if goal is None: raise ValueError("no goal set")
            r = status(goal, ledger, (today := date.fromisoformat(x.today) if x.today else date.today()))
            if x.cmd == "report":
                when = projected_date(goal, ledger, today)
                if x.json:
                    print(json.dumps({"saved": r["saved"], "target": goal.target_cents, "diff": r["diff"], "state": r["state"],
                                      "needed_per_month": required_monthly(goal, today, r["saved"]),
                                      "projected": when.isoformat() if when else None,
                                      "entries": sum(d.date <= today for d in ledger.deposits())}))
                    return
                print(f"Saved: {format_money(r['saved'])}\nTarget: {format_money(goal.target_cents)} by {goal.target_date}")
                print(f"Status: {r['state']} ({format_money(r['diff'])})\nNeeded per month: {format_money(required_monthly(goal, today, r['saved']))}")
                print(f"Projected: {when or 'unknown'}")
                return
            print(f"Saved {format_money(r['saved'])} of {format_money(goal.target_cents)} ({r['state']})")
        if x.cmd in ("add", "withdraw", "goal", "import", "recur", "remove"): history.remember(x.data, before)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(2)
main()
