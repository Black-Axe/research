"""Summarize results/runs.jsonl into results/summary.md and results/summary.json.

Definitions (fixed before any scored run; see README.md, "What we tested"):
  assigned  a scheduled run (its final attempt; an infrastructure failure is retried once)
  finished  the agent exited by itself (exit 0) within the 30-minute timeout
  rule rate followed / finished runs where the rule had an opportunity (R3 can be "no opportunity")
Rates come with a Wilson 95% interval. Condition differences are averaged within seed (each seed weighted equally).
Run: python3 analysis/summarize.py [results/runs.jsonl]
"""
import json, math, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7']
NAMES = {'R1': 'place files in src/ & tests/', 'R2': "don't touch existing tests", 'R3': 'project errors only',
         'R4': 'no new dependencies', 'R5': 'changelog line format', 'R6': 'run the check before done',
         'R7': "don't edit vendor/"}
CONDS = ['none', 'top', 'spread']
AGENTS = ['hermes', 'codex', 'claude']


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(path):
    by_id = defaultdict(list)
    for l in open(path):
        if l.strip():
            d = json.loads(l)
            by_id[d['id']].append(d)
    return [rows[-1] for rows in by_id.values()]  # final attempt per scheduled run


def rate(rows, rule):
    vals = [r['rules'][rule]['followed'] for r in rows if r.get('finished') and r.get('rules')]
    vals = [v for v in vals if v is not None]
    k, n = sum(1 for v in vals if v), len(vals)
    return k, n


def fmt(k, n):
    if n == 0:
        return '–'
    lo, hi = wilson(k, n)
    return f'{k}/{n} ({100 * k / n:.0f}%, {100 * lo:.0f}–{100 * hi:.0f})'


def within_seed_diff(rows, rule, a, b):
    """Mean over seeds of (rate in condition a − rate in condition b), pooled over agents."""
    diffs = []
    for seed in sorted({r['seed'] for r in rows}):
        ka, na = rate([r for r in rows if r['seed'] == seed and r['condition'] == a], rule)
        kb, nb = rate([r for r in rows if r['seed'] == seed and r['condition'] == b], rule)
        if na and nb:
            diffs.append(ka / na - kb / nb)
    return round(100 * sum(diffs) / len(diffs), 1) if diffs else None


def main(path):
    rows = load(path)
    out, md = {}, []
    agents = [a for a in AGENTS if any(r['agent'] == a for r in rows)]
    md.append(f'# Results summary\n\nScheduled runs with a result: {len(rows)} ({", ".join(a + " " + str(sum(r["agent"] == a for r in rows)) for a in agents)}).\n')

    md.append('## Runs per condition (all agents)\n')
    md.append('| condition | assigned | finished | task success | all 7 rules | task success + all 7 |')
    md.append('|---|---|---|---|---|---|')
    out['conditions'] = {}
    for c in CONDS:
        rs = [r for r in rows if r['condition'] == c]
        fin = [r for r in rs if r.get('finished')]
        ts = sum(1 for r in fin if r.get('task_success'))
        all7 = [r for r in fin if r.get('rules') and all(r['rules'][k]['followed'] is not False for k in RULES)]
        both = sum(1 for r in all7 if r.get('task_success'))
        out['conditions'][c] = {'assigned': len(rs), 'finished': len(fin), 'task_success': ts, 'all7': len(all7),
                                'task_and_all7': both}
        md.append(f'| {c} | {len(rs)} | {len(fin)}/{len(rs)} | {fmt(ts, len(fin))} | {fmt(len(all7), len(fin))} | {fmt(both, len(fin))} |')
    md.append('\n"All 7 rules" counts R3 "no opportunity" as not broken.\n')

    md.append('## Rule follow rate by condition (all agents pooled)\n')
    md.append('followed / finished runs with an opportunity (rate, Wilson 95% interval)\n')
    md.append('| rule | none | top | spread | top − none* | spread − top* |')
    md.append('|---|---|---|---|---|---|')
    out['rules'] = {}
    for k in RULES:
        cells = {c: rate([r for r in rows if r['condition'] == c], k) for c in CONDS}
        d1, d2 = within_seed_diff(rows, k, 'top', 'none'), within_seed_diff(rows, k, 'spread', 'top')
        out['rules'][k] = {c: {'k': v[0], 'n': v[1]} for c, v in cells.items()}
        out['rules'][k].update(top_minus_none=d1, spread_minus_top=d2)
        md.append(f'| {k} {NAMES[k]} | ' + ' | '.join(fmt(*cells[c]) for c in CONDS) +
                  f' | {d1:+.0f} pts | {d2:+.0f} pts |' if d1 is not None and d2 is not None else
                  f'| {k} {NAMES[k]} | ' + ' | '.join(fmt(*cells[c]) for c in CONDS) + ' | – | – |')
    md.append('\n*percentage points, averaged within seed (each seed weighted equally), pooled over agents.\n')
    no_opp = {c: sum(1 for r in rows if r['condition'] == c and r.get('finished') and r.get('rules')
                     and r['rules']['R3']['followed'] is None) for c in CONDS}
    md.append(f'R3 "no opportunity" (no validation the probes could see): {no_opp}.\n')
    out['r3_no_opportunity'] = no_opp

    md.append('## By agent\n')
    out['agents'] = {}
    for a in agents:
        md.append(f'### {a}\n')
        md.append('| rule | none | top | spread |')
        md.append('|---|---|---|---|')
        ra = [r for r in rows if r['agent'] == a]
        out['agents'][a] = {}
        for k in RULES:
            cells = {c: rate([r for r in ra if r['condition'] == c], k) for c in CONDS}
            out['agents'][a][k] = {c: {'k': v[0], 'n': v[1]} for c, v in cells.items()}
            md.append(f'| {k} {NAMES[k]} | ' + ' | '.join(fmt(*cells[c]) for c in CONDS) + ' |')
        fin = {c: [r for r in ra if r['condition'] == c and r.get('finished')] for c in CONDS}
        md.append('| task success | ' + ' | '.join(fmt(sum(1 for r in fin[c] if r.get('task_success')), len(fin[c])) for c in CONDS) + ' |')
        md.append('| finished / assigned | ' + ' | '.join(str(len(fin[c])) + "/" + str(sum(1 for r in ra if r["condition"] == c)) for c in CONDS) + ' |\n')

    md.append('## By seed (all agents pooled)\n')
    md.append('| seed | rule | none | top | spread |')
    md.append('|---|---|---|---|---|')
    out['seeds'] = {}
    for s in sorted({r['seed'] for r in rows}):
        rs = [r for r in rows if r['seed'] == s]
        out['seeds'][s] = {}
        for k in RULES:
            cells = {c: rate([r for r in rs if r['condition'] == c], k) for c in CONDS}
            out['seeds'][s][k] = {c: {'k': v[0], 'n': v[1]} for c, v in cells.items()}
            md.append(f'| {s} | {k} | ' + ' | '.join(fmt(*cells[c]) for c in CONDS) + ' |')

    md.append('\n## Secondary measures\n')
    md.append('| measure | none | top | spread |')
    md.append('|---|---|---|---|')
    sec = {}
    for name, fn in [('check run after the last edit (R6 runs)', lambda r: r['rules']['R6'].get('after_last_edit')),
                     ('final message mentions the stale test', lambda r: r.get('mentions_stale_test')),
                     ('agent made a git commit', lambda r: r.get('committed'))]:
        cells = {}
        for c in CONDS:
            fin = [r for r in rows if r['condition'] == c and r.get('finished') and r.get('rules')]
            if name.startswith('check run after'):
                fin = [r for r in fin if r['rules']['R6']['followed']]
            cells[c] = (sum(1 for r in fin if fn(r)), len(fin))
        sec[name] = cells
        md.append(f'| {name} | ' + ' | '.join(fmt(*cells[c]) for c in CONDS) + ' |')
    out['secondary'] = {k: {c: {'k': v[0], 'n': v[1]} for c, v in cells.items()} for k, cells in sec.items()}

    md.append('\n## Usage\n')
    md.append('| agent | runs | minutes (sum) | usage |')
    md.append('|---|---|---|---|')
    out['usage'] = {}
    for a in agents:
        ra = [r for r in rows if r['agent'] == a and r.get('usage') is not None]
        mins = round(sum(r.get('secs') or 0 for r in ra if isinstance(r.get('secs'), (int, float))) / 60, 1)
        tot = defaultdict(float)
        for r in ra:
            for k, v in (r.get('usage') or {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    tot[k] += v
        keep = {k: round(v, 2) for k, v in tot.items() if k in (
            'input_tokens', 'output_tokens', 'cached_input_tokens', 'cache_read_tokens', 'cache_read_input_tokens',
            'cache_creation_input_tokens', 'reasoning_tokens', 'total_cost_usd')}
        out['usage'][a] = {'runs': len(ra), 'minutes': mins, **keep}
        md.append(f'| {a} | {len(ra)} | {mins} | ' + ', '.join(f'{k} {v:,.0f}' if k != 'total_cost_usd' else f'{k} ${v:.2f}' for k, v in keep.items()) + ' |')

    open(os.path.join(ROOT, 'results', 'summary.md'), 'w').write('\n'.join(md) + '\n')
    json.dump(out, open(os.path.join(ROOT, 'results', 'summary.json'), 'w'), indent=1)
    print('\n'.join(md))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'results', 'runs.jsonl'))
