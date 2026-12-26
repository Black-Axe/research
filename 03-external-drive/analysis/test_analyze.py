#!/usr/bin/env python3
"""Self-check: the analysis gives the planned outcome on synthetic data built to land clearly on each side."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import analyze  # noqa


def rows(cold_ratio, t7_write, warm_ok=True, drop=0, bad_p1=0):
    out = []
    for s in (1, 2):
        for b in range(1, 11):
            if b <= drop:
                continue
            j = (b % 3) * 0.01
            out += [{'session': s, 'block': b, 'kind': 't7cold', 'valid': True, 'wall_s': 12 * cold_ratio * (1 + j)},
                    {'session': s, 'block': b, 'kind': 't7warm', 'valid': warm_ok, 'wall_s': 12 * (1 - j),
                     'write_tps': t7_write * (1 + j), 'p1_holds': True, 'resident_gb_after': 17.8},
                    {'session': s, 'block': b, 'kind': 'intwarm', 'valid': True, 'wall_s': 12,
                     'write_tps': 68.0, 'p1_holds': not (s == 1 and b <= bad_p1), 'resident_gb_after': 17.8}]
    return out


def main():
    cases = [('clear yes', rows(3.8, 68.5), {'P1': 'supported', 'P2': 'supported', 'P3': 'supported'}),
             ('clear no', rows(1.2, 50.0, bad_p1=2), {'P1': 'not supported', 'P2': 'not supported',
                                                    'P3': 'not supported'}),
             ('one P1 miss', rows(3.8, 68.5, bad_p1=1), {'P1': 'inconclusive'}),
             ('near the bars', rows(1.96, 68.0 * 1.04), {'P2': 'inconclusive', 'P3': 'inconclusive'}),
             ('too few blocks', rows(3.8, 68.5, drop=3), {'P1': 'inconclusive', 'P2': 'inconclusive', 'P3': 'inconclusive'}),
             ('invalid warm calls', rows(3.8, 68.5, warm_ok=False), {'P2': 'inconclusive', 'P3': 'inconclusive'})]
    fails = []
    for name, data, want in cases:
        got, _ = analyze(data)
        for k, v in want.items():
            if got[k]['outcome'] != v:
                fails.append(f'{name}: {k} gave {got[k]["outcome"]!r}, expected {v!r} ({got[k]["detail"]})')
    a, _ = analyze(rows(3.8, 68.5))
    b, _ = analyze(rows(3.8, 68.5))
    if a != b:
        fails.append('the analysis is not reproducible with the fixed seed')
    if fails:
        print('\n'.join(fails))
        return 1
    print(f'analysis self-check passed: {len(cases)} synthetic cases, reproducible')
    return 0


if __name__ == '__main__':
    sys.exit(main())
