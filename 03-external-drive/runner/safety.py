"""Safety for study 04: free-memory readings, a watchdog that kills a whole process group, and guarded runs.

The watchdog stops the call if free memory falls below its floor or if a reading fails (fail closed). It covers
everything from the first preparation step to the end of the call. Nothing here locks or reserves memory.
"""
import os
import re
import signal
import subprocess
import threading
import time


READ_TIMEOUT = 2  # seconds; a slower reading counts as a failed reading


class ReadingError(Exception):
    pass


def free_pct():
    """macOS 'System-wide memory free percentage' as an int. Raises ReadingError on any failure."""
    try:
        p = subprocess.run(['memory_pressure', '-Q'], capture_output=True, text=True, timeout=READ_TIMEOUT)
    except Exception as e:  # noqa: BLE001  includes a reading slower than READ_TIMEOUT
        raise ReadingError(f'memory_pressure failed: {e}')
    if p.returncode:
        raise ReadingError(f'memory_pressure exited {p.returncode}')
    out = p.stdout
    m = re.search(r'free percentage:\s*(\d+)%', out)
    if not m:
        raise ReadingError('memory_pressure gave no free percentage')
    return int(m.group(1))


def kill_group(pgid):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError):  # group gone (macOS gives EPERM for a zombie-only group)
            return
        time.sleep(0.5)


class Watchdog:
    """with Watchdog(15) as wd: ... wd.run(cmd) ...   wd.tripped holds the reason once it fired."""

    def __init__(self, min_pct, reader=free_pct, interval=2.0):
        self.min_pct, self.reader, self.interval = min_pct, reader, interval
        self.tripped = None
        self.pgid = None
        self.samples = []  # [seconds since start, free % or error text]
        self._t0 = time.monotonic()
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def _check(self):
        t = round(time.monotonic() - self._t0, 1)
        try:
            f = self.reader()
        except Exception as e:  # noqa: BLE001  fail closed on any reading problem
            self.samples.append([t, f'error: {e}'])
            return f'memory reading failed: {e}'
        self.samples.append([t, f])
        if f < self.min_pct:
            return f'free memory {f}% < {self.min_pct}%'
        return None

    def _loop(self):
        nxt = time.monotonic()
        while not self._stop.is_set():
            nxt += self.interval  # fixed schedule: reading time counts inside the interval
            reason = self._check()
            if reason:
                with self._lock:
                    self.tripped = self.tripped or reason
                    if self.pgid:
                        kill_group(self.pgid)
                return
            self._stop.wait(max(0.0, nxt - time.monotonic()))

    def __enter__(self):
        reason = self._check()
        if reason:
            self.tripped = reason
        else:
            self._t = threading.Thread(target=self._loop, daemon=True)
            self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if getattr(self, '_t', None):
            self._t.join(timeout=30)
        return False

    def run(self, cmd, stdout, stderr, timeout=1800):
        """Run cmd in its own process group. Returns {'rc', 'wall_s', 'stopped'}; never leaves the group alive."""
        t0 = time.monotonic()
        with self._lock:  # the check and the launch are one step, so a trip cannot slip between them
            if self.tripped:
                return {'rc': None, 'wall_s': 0.0, 'stopped': self.tripped}
            p = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, start_new_session=True)
            self.pgid = p.pid
        try:
            rc = p.wait(timeout=timeout)
            stopped = self.tripped
        except subprocess.TimeoutExpired:
            stopped = f'timeout after {timeout}s'
            rc = None
        finally:
            kill_group(p.pid)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            with self._lock:
                self.pgid = None
        return {'rc': rc, 'wall_s': round(time.monotonic() - t0, 3), 'stopped': stopped or self.tripped}
