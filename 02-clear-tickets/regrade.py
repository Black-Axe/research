"""Regrade every run in a results file against the current graders, in place.
Usage: python3 regrade.py results/results.jsonl [--runs-root DIR]

Use after changing a hidden check. Rows keep their run metadata (card, status, time, summary); only the
grading fields are replaced. Each run folder must still exist under <runs-root>/<task>/<variant>-<run>."""
import argparse, json, os
from grade import grade

p = argparse.ArgumentParser(); p.add_argument('results')
p.add_argument('--runs-root', default=os.path.expanduser('~/eval-kit-runs'))
a = p.parse_args()
rows = [json.loads(l) for l in open(a.results) if l.strip()]
for r in rows:
    if 'error' in r:
        continue
    w = os.path.join(a.runs_root, r['task'], f"{r['variant']}-{r['run']}")
    before = r['hidden_passed'], r['hidden_total']
    r.update(grade(r['task'], w))
    if os.path.exists(w + '.result.json'):
        json.dump(r, open(w + '.result.json', 'w'))
    if before != (r['hidden_passed'], r['hidden_total']) or r['failed']:
        print(r['task'], r['variant'], r['run'], f'{before[0]}/{before[1]} -> {r["hidden_passed"]}/{r["hidden_total"]}', r['failed'])
with open(a.results, 'w') as f:
    f.writelines(json.dumps(r) + '\n' for r in rows)
