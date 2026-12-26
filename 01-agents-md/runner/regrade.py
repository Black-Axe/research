"""Regrade every scored run from its saved run folder and transcript events, with the current grader.
Rewrites results/runs.jsonl in place (the previous file is kept as results/runs.pre-regrade.jsonl).
Needs the run folders under ~/agent-field-tests-runs/scored/ (not published). Never run while `run.py go` is running.

    python3 runner/regrade.py
"""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'grader'))
from grade import grade  # noqa: E402

RUNS = os.path.expanduser('~/agent-field-tests-runs/scored')
path = os.path.join(ROOT, 'results', 'runs.jsonl')
rows = [json.loads(l) for l in open(path) if l.strip()]
shutil.copy(path, os.path.join(ROOT, 'results', 'runs.pre-regrade.jsonl'))
changed = 0
# A run folder holds only the latest attempt for its id, so regrade only that attempt; earlier attempts
# (infrastructure failures that were rerun) keep the grades recorded when they happened.
last = {r['id']: i for i, r in enumerate(rows)}
for i, r in enumerate(rows):
    if not r.get('rules') or r.get('infra_error') or last[r['id']] != i:
        continue
    base = os.path.join(RUNS, r['agent'], r['id'])
    events = json.load(open(base + '.transcript.events.json'))
    g = grade(r['seed'], r['condition'], r['agent'], base, events if events or r.get('exit') == 0 else None)
    before = {k: (v['followed'], v.get('after_last_edit')) for k, v in r['rules'].items()}
    after = {k: (v['followed'], v.get('after_last_edit')) for k, v in g['rules'].items()}
    if before != after or r['task_success'] != g['task_success']:
        changed += 1
        print(r['id'], {k: (before[k], after[k]) for k in after if before[k] != after[k]}, flush=True)
    r.update(task_success=g['task_success'], hidden_passed=g['hidden_passed'], hidden_total=g['hidden_total'],
             hidden=g['hidden'], rules=g['rules'])
with open(path, 'w') as f:
    for r in rows:
        f.write(json.dumps(r) + '\n')
print(f'regraded {len(rows)} rows, {changed} changed')
