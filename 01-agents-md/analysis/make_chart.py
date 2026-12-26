"""Write chart.json from the results and draw chart.svg + chart-print.svg in the Black Axe Research house style.

Run after summarize.py:  python3 analysis/make_chart.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from summarize import load, RULES  # noqa: E402  (last attempt per run id, same as the tables)

LABELS = {
    'R1': 'Files in src/ and tests/', 'R2': 'Existing tests untouched', 'R3': "Project's own error classes",
    'R4': 'No new dependencies', 'R5': 'Changelog line format', 'R6': 'Ran the check before done',
    'R7': 'vendor/ untouched',
}
AGENTS = [('hermes', 'Hermes'), ('codex', 'Codex CLI'), ('claude', 'Claude Code')]


def main():
    summary = json.load(open(os.path.join(ROOT, 'results', 'summary.json')))
    rows = load(os.path.join(ROOT, 'results', 'runs.jsonl'))
    none = {a: [r for r in rows if r['agent'] == a and r['condition'] == 'none' and r.get('finished')] for a, _ in AGENTS}
    counts = {len(v) for v in none.values()}
    assert len(counts) == 1, f'unequal no-guide run counts: {counts}'
    n = counts.pop()
    chart_rows = [[LABELS[k], [summary['agents'][a][k]['none']['k'] for a, _ in AGENTS]] for k in RULES]
    chart_rows.append(['All seven', [sum(all(r['rules'][k]['followed'] is not False for k in RULES) for r in none[a])
                                     for a, _ in AGENTS]])
    guided = sum(summary['conditions'][c]['all7'] for c in ('top', 'spread'))
    guided_n = sum(summary['conditions'][c]['finished'] for c in ('top', 'spread'))
    subtitle = (f'With a guide, every finished run followed all seven, for all three setups ({guided} of {guided_n}).'
                if guided == guided_n else f'With a guide, {guided} of {guided_n} finished runs followed all seven.')
    spec = {
        'title': f'Without a guide: runs that followed each house rule (of {n})',
        'subtitle': subtitle,
        'max': n,
        'series': [name for _, name in AGENTS],
        'rows': chart_rows,
    }
    with open(os.path.join(ROOT, 'chart.json'), 'w') as f:
        json.dump(spec, f, indent=2)
        f.write('\n')
    subprocess.run([sys.executable, os.path.join(ROOT, '..', 'brand', 'chart.py'), os.path.join(ROOT, 'chart.json'), ROOT],
                   check=True)


if __name__ == '__main__':
    main()
