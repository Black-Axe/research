#!/usr/bin/env python3
"""Hardware check, run before registration and before each session: on both drives, a real llama-bench call in
the run box is stopped, with its whole process group, when memory 'falls' or a reading fails mid-call.

Usage: ~/local-models/tools/venv/bin/python hwtest.py   (exit 0 = all four stops worked)
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import BENCH, MODEL, RUNBOX  # noqa
from safety import Watchdog, free_pct  # noqa

AFTER = 8  # seconds into the call when the fake problem starts


def low_after(t0):
    return lambda: min(free_pct(), 90 if time.monotonic() - t0 < AFTER else 10)  # real reading kept


def broken_after(t0):
    def r():
        if time.monotonic() - t0 >= AFTER:
            raise RuntimeError('simulated reading failure')
        return free_pct()  # real reading until the simulated failure
    return r


def main():
    fails = []
    for drive in ('int', 't7'):
        for name, make in (('low memory', low_after), ('failed reading', broken_after)):
            t0 = time.monotonic()
            with Watchdog(15, reader=make(t0), interval=1) as wd:
                r = wd.run([RUNBOX, *BENCH, '-m', MODEL[drive]], subprocess.DEVNULL, subprocess.DEVNULL, timeout=600)
            left = subprocess.run(['pgrep', '-f', 'llama-bench'], capture_output=True).stdout.strip()
            ok = r['stopped'] and AFTER <= r['wall_s'] < AFTER + 6 and not left
            print(f'{drive:3} {name:14}: stopped after {r["wall_s"]:.1f}s ({r["stopped"]}), '
                  f'leftover processes: {"none" if not left else left.decode()} -> {"OK" if ok else "FAIL"}')
            if not ok:
                fails.append((drive, name))
            time.sleep(3)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
