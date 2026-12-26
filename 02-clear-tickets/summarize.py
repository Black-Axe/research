"""Summarize results with every denominator explicit.
Usage: python3 summarize.py results/results.jsonl [--md]

Columns and their denominators are defined once, in outcomes.py.
"""
import collections, sys
from outcomes import groups, load

rows, errors = load(sys.argv[1])
md = '--md' in sys.argv
cols = ['task', 'variant', 'attempted', 'said_done', 'own_ok', 'all_hidden', 'core', 'clarified', 'hidden checks passed (mean)', 'most missed']
out = []
for (task, var), g in groups(rows).items():
    done = g['done']; n = len(done)
    f = lambda k: f'{g[k]}/{n}'
    miss = collections.Counter(x for r in done for x in r['failed']).most_common(3)
    mean = (sum(r['hidden_passed'] for r in done) / n) if n else 0
    tot = done[0]['hidden_total'] if done else 0
    out.append([task, var[-1].upper(), str(g['attempted']), f"{n}/{g['attempted']}", f('own_ok'), f('all_hidden'),
                f('core'), f('clarified'), f'{mean:.1f}/{tot}', ', '.join(f'{k} ({v})' for k, v in miss) or '-'])
ungraded = sum(len(g['done']) - g['graded'] for g in groups(rows).values())
if md:
    print('| ' + ' | '.join(cols) + ' |'); print('|' + '---|' * len(cols))
    for o in out: print('| ' + ' | '.join(o) + ' |')
else:
    w = [max(len(x) for x in col) for col in zip(cols, *out)]
    for o in [cols] + out: print('  '.join(x.ljust(k) for x, k in zip(o, w)))
print(f'\n{len(rows)} runs ({len(errors)} runner errors not counted; {ungraded} completed runs could not be graded and count as failing). '
      'Repeated runs of a few tasks by one agent setup: not a model ranking.')
