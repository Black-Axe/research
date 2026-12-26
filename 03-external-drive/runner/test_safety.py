#!/usr/bin/env python3
"""Self-check (no hardware): the watchdog kills a whole process group on low memory or a failed reading, and
leaves a healthy run alone; the gates and the schedule behave as the plan says."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gates import block_order, cold_gate, make_schedule, p1_holds, warm_gate  # noqa
from safety import Watchdog  # noqa

CHILD = ['/bin/sh', '-c', 'sleep 60 & sleep 60; wait']  # a group with a grandchild


def alive(pgid):
    return subprocess.run(['pgrep', '-g', str(pgid)], capture_output=True).returncode == 0


def watched(reader, wd_min=15):
    with Watchdog(wd_min, reader=reader, interval=0.2) as wd:
        t0 = time.monotonic()
        r = wd.run(CHILD, subprocess.DEVNULL, subprocess.DEVNULL, timeout=5)
        return r, time.monotonic() - t0


def main():
    fails = []
    readings = iter([90, 90, 10] + [10] * 100)
    r, t = watched(lambda: next(readings))
    if not (r['stopped'] and 'free memory 10%' in r['stopped'] and t < 4):
        fails.append(f'low memory did not stop the run quickly: {r} after {t:.1f}s')

    calls = {'n': 0}

    def broken():
        calls['n'] += 1
        if calls['n'] > 2:
            raise RuntimeError('no reading')
        return 90
    r, t = watched(broken)
    if not (r['stopped'] and 'reading failed' in r['stopped'] and t < 4):
        fails.append(f'a failed reading did not stop the run: {r}')

    r, t = watched(lambda: 90)
    if not (r['stopped'] and r['stopped'].startswith('timeout')):
        fails.append(f'a healthy run was stopped by the watchdog or not by the timeout: {r}')

    with Watchdog(15, reader=lambda: 5, interval=0.2) as wd:
        r = wd.run(CHILD, subprocess.DEVNULL, subprocess.DEVNULL, timeout=5)
    if r['rc'] is not None or r['wall_s'] != 0.0:
        fails.append(f'a call started although memory was already low: {r}')

    if subprocess.run(['pgrep', '-f', 'sleep 60 & sleep 60'], capture_output=True).returncode == 0:
        fails.append('a stopped run left processes behind')

    page = 16384
    def res(t, e, o): return {'table': {'pages': 100, 'resident_pages': t, 'page_bytes': page},
                              'experts': {'pages': 100, 'resident_pages': e, 'page_bytes': page},
                              'other': {'pages': 100, 'resident_pages': o, 'page_bytes': page}}
    checks = [(cold_gate(res(0, 0, 0)) is None, 'cold gate passes an empty cache'),
              (cold_gate(res(0, 1, 0)) is not None, 'cold gate fails one resident page'),
              (warm_gate(res(0, 99, 85)) is None, 'warm gate passes experts 99%, other 85%'),
              (warm_gate(res(0, 98, 100)) is not None, 'warm gate fails experts 98%'),
              (warm_gate(res(0, 100, 84)) is not None, 'warm gate fails other 84%'),
              (p1_holds(res(5, 100, 100)), 'P1 holds at table 5%'),
              (not p1_holds(res(6, 100, 100)), 'P1 fails at table 6%'),
              (block_order(1) == ['t7cold', 't7warm', 'intwarm'], 'odd block order'),
              (block_order(2) == ['intwarm', 't7cold', 't7warm'], 'even block order'),
              (len(make_schedule()) == 60, '60 scheduled calls')]
    fails += [f'gate check failed: {why}' for ok, why in checks if not ok]

    big = {'table': {'pages': 703142, 'resident_pages': 0, 'page_bytes': page},
           'experts': {'pages': 959349, 'resident_pages': 959349, 'page_bytes': page},
           'other': {'pages': 200000, 'resident_pages': 200000, 'page_bytes': page}}
    if p1_holds(big):  # 18.99 GB resident: over the 18.5 GB bound
        fails.append('P1 ignored the 18.5 GB bound')

    if fails:
        print('\n'.join(fails))
        return 1
    print('safety self-check passed: 5 watchdog checks, 11 gate and schedule checks')
    return 0


if __name__ == '__main__':
    sys.exit(main())
