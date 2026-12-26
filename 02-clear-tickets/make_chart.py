"""Write chart.json from results/results.jsonl and draw chart.svg + chart-print.svg in the Black Axe Research style.

Usage: python3 make_chart.py
Uses the outcome definitions in outcomes.py, the same ones summarize.py uses.
"""
import json
import os
import subprocess
import sys

from outcomes import groups, load

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = [('preview', 'Notification preview'), ('joblog', 'Job log'), ('ledger', 'Bill splitting')]


def main():
    rows, _errors = load(os.path.join(HERE, 'results', 'results.jsonl'))
    g = groups(rows)
    total = {v: sum(g[t, v]['all_hidden'] for t, _ in TASKS) for v in ('variant-a', 'variant-b')}
    n = {v: sum(len(g[t, v]['done']) for t, _ in TASKS) for v in ('variant-a', 'variant-b')}
    own = sum(g[k]['own_ok'] for k in g)
    attempted = sum(g[k]['attempted'] for k in g)
    spec = {
        'title': 'Runs that passed every hidden check',
        'subtitle': f'Its own tests passed in {own} of {attempted} runs, with either ticket.',
        'series': ['Original ticket', 'Clarified ticket'],
        'rows': [[label, [[g[t, v]['all_hidden'], len(g[t, v]['done'])] for v in ('variant-a', 'variant-b')]] for t, label in TASKS]
        + [['All three tasks', [[total[v], n[v]] for v in ('variant-a', 'variant-b')]]],
    }
    with open(os.path.join(HERE, 'chart.json'), 'w') as f:
        json.dump(spec, f, indent=2)
        f.write('\n')
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'brand', 'chart.py'), os.path.join(HERE, 'chart.json'), HERE],
                   check=True)


if __name__ == '__main__':
    main()
