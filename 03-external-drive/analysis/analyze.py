#!/usr/bin/env python3
"""Study 04 analysis, as fixed in the plan. Reads the scored attempts and writes results/predictions.json and
results/summary.json.

P1: every valid warm call's after-call snapshot has the table under 6% and the model file under 18.5 GB resident.
    Supported: all hold. Not supported: two or more fail. One failure: inconclusive. Always inconclusive with
    fewer than 8 blocks per session where both warm calls are valid.
P2: per block, T7 cold wall time / T7 warm wall time. Median pooled over sessions; 95% percentile bootstrap,
    resampling whole blocks within each session, 10,000 resamples, seed 20261219. Supported: low end >= 2.
    Not supported: high end < 2.
P3: per block, T7 warm writing speed / internal warm writing speed - 1. Same estimate. Supported: interval inside
    (-5%, +5%). Not supported: interval wholly outside it.
Fewer than 8 valid blocks in a session for P2 or P3: inconclusive.
"""
import json
import os
import random
import statistics
import sys

SEED, B, MIN_BLOCKS = 20261219, 10000, 8


def blocks(rows):
    """rows: result dicts with session, block, kind. -> {(session, block): {kind: result}} for valid results."""
    out = {}
    for r in rows:
        if r.get('valid'):
            out.setdefault((r['session'], r['block']), {})[r['kind']] = r
    return out


def boot(per_session, rng):
    """per_session: {session: [values]} -> (median, low, high)."""
    pooled = [v for vs in per_session.values() for v in vs]
    meds = []
    for _ in range(B):
        sample = [v for vs in per_session.values() for v in (rng.choice(vs) for _ in vs)]
        meds.append(statistics.median(sample))
    meds.sort()
    return statistics.median(pooled), meds[int(0.025 * B)], meds[int(0.975 * B) - 1]


def metric(bl, need, f):
    per = {}
    for (s, _), k in sorted(bl.items()):
        if all(n in k for n in need):
            per.setdefault(s, []).append(f(k))
    return per


def analyze(rows, sessions=(1, 2)):
    rng = random.Random(SEED)
    pred, summ = {}, {}
    bl = blocks(rows)
    warm = [r for r in rows if r.get('valid') and r['kind'] in ('t7warm', 'intwarm')]
    fails = [r for r in warm if not r['p1_holds']]
    p1_blocks = {s: sum(1 for (ss, _), k in bl.items() if ss == s and 't7warm' in k and 'intwarm' in k)
                 for s in sessions}
    if any(c < MIN_BLOCKS for c in p1_blocks.values()):
        out = 'inconclusive'
    else:
        out = 'supported' if not fails else ('not supported' if len(fails) >= 2 else 'inconclusive')
    pred['P1'] = {'outcome': out, 'detail': f'{len(warm) - len(fails)} of {len(warm)} valid warm calls held; '
                                            f'blocks with both warm calls valid: {p1_blocks}'}
    summ['P1'] = {'warm_calls': len(warm), 'failed': len(fails), 'blocks': p1_blocks,
                  'max_resident_gb_after': max((r['resident_gb_after'] for r in warm), default=None),
                  'per_call': [{'id': r.get('id'), 'res_after': r.get('res_after'), 'pages': r.get('pages'),
                                'resident_gb_after': r['resident_gb_after'], 'holds': r['p1_holds']}
                               for r in warm]}
    summ['invalid_calls'] = [{'id': r.get('id'), 'kind': r.get('kind'), 'reason': r.get('reason')}
                             for r in rows if not r.get('valid')]
    # Version 2, descriptive only: internal warm calls that needed the prefetch step, and their speed and table
    # residency beside those that did not. No call is excluded on this basis.
    iw = [r for r in rows if r.get('kind') == 'intwarm' and r.get('valid')]
    def _desc(group):
        return {'calls': len(group),
                'median_write_tps': (statistics.median([r['write_tps'] for r in group if r.get('write_tps')])
                                     if any(r.get('write_tps') for r in group) else None),
                'max_table_pages_after': max(((r.get('res_after') or {}).get('table', 0) for r in group),
                                             default=None)}
    summ['prefetch'] = {'used': _desc([r for r in iw if r.get('prefetch_rounds')]),
                        'not_used': _desc([r for r in iw if not r.get('prefetch_rounds')]),
                        'ids_used': [r.get('id') for r in iw if r.get('prefetch_rounds')]}
    for pid, need, f, verdict in (
            ('P2', ('t7cold', 't7warm'), lambda k: k['t7cold']['wall_s'] / k['t7warm']['wall_s'],
             lambda m, lo, hi: 'supported' if lo >= 2 else ('not supported' if hi < 2 else 'inconclusive')),
            ('P3', ('t7warm', 'intwarm'), lambda k: k['t7warm']['write_tps'] / k['intwarm']['write_tps'] - 1,
             lambda m, lo, hi: 'supported' if (lo > -0.05 and hi < 0.05) else
             ('not supported' if (hi <= -0.05 or lo >= 0.05) else 'inconclusive'))):
        per = metric(bl, need, f)
        counts = {s: len(per.get(s, [])) for s in sessions}
        if any(c < MIN_BLOCKS for c in counts.values()):
            pred[pid] = {'outcome': 'inconclusive', 'detail': f'too few valid blocks per session: {counts}'}
            summ[pid] = {'blocks': counts}
            continue
        m, lo, hi = boot(per, rng)
        unit = '' if pid == 'P2' else ' (share)'
        pred[pid] = {'outcome': verdict(m, lo, hi),
                     'detail': f'median {m:.3f}{unit}, 95% interval {lo:.3f} to {hi:.3f}, blocks {counts}'}
        summ[pid] = {'median': m, 'low': lo, 'high': hi, 'blocks': counts,
                     'by_session': {s: statistics.median(v) for s, v in per.items()}}
    return pred, summ


def main():
    study = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(os.path.dirname(study), 'tools'))
    from record import scored
    spec = json.load(open(os.path.join(study, 'study.json')))
    rows_by_id = {spec['schedule']['id'].format(**r): r for r in json.load(open(os.path.join(study, 'schedule.json')))}
    rows = [{**e['result'], **rows_by_id[e['id']], 'id': e['id']} for e in scored(study)]
    pred, summ = analyze(rows)
    os.makedirs(os.path.join(study, 'results'), exist_ok=True)
    for name, obj in (('predictions.json', pred), ('summary.json', summ)):
        with open(os.path.join(study, 'results', name), 'w') as f:
            json.dump(obj, f, indent=2, sort_keys=True)
            f.write('\n')
    print(json.dumps(pred, indent=2))


if __name__ == '__main__':
    main()
