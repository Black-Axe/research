"""Check every task's grader.

- reference:   must pass every hidden check;
- alt_reading: a fair but different reading of variant A; must fail exactly the clarified checks in task.json
               (so core checks don't depend on how the vague sentence is read, and clarified checks do);
- seed:        shown for scale; should fail most checks.

Usage: python3 selfcheck.py   (exit 1 if any expectation fails)"""
import json, os, shutil, sys, tempfile
from grade import grade, here

ok = True
for task in sorted(os.listdir(os.path.join(here, 'tasks'))):
    t = os.path.join(here, 'tasks', task)
    meta = json.load(open(os.path.join(t, 'task.json')))
    for label in ('seed', 'reference', 'alt_reading'):
        src = os.path.join(t, 'grader', label + '.py')
        if label != 'seed' and not os.path.exists(src):
            print(f"{task:9} {label:12} missing grader/{label}.py   <-- UNEXPECTED"); ok = False
            continue
        w = os.path.join(tempfile.mkdtemp(), 'w')
        shutil.copytree(os.path.join(t, 'variant-a'), w)
        if label != 'seed':
            shutil.copy(src, os.path.join(w, meta['module']))
        r = grade(task, w)
        line = f"{task:9} {label:12} {r['hidden_passed']:2}/{r['hidden_total']}"
        if label == 'reference':
            good = r['graded_ok'] and not r['failed']
        elif label == 'alt_reading':
            good = r['graded_ok'] and sorted(r['failed']) == sorted(meta['clarified_checks'])
            line += f"  fails: {', '.join(r['failed']) or '-'}"
        else:
            good = True
        print(line + ('' if good else '   <-- UNEXPECTED'))
        ok = ok and good
sys.exit(0 if ok else 1)
