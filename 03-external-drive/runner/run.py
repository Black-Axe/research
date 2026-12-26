#!/usr/bin/env python3
"""Study 04 runner: Qwen4 file-cache residency and cold/warm cost on the internal SSD and a Samsung T7.

  run.py session <1|2> --internal DIR     scored session: every call goes through tools/record.py
  run.py pilot --out DIR [--blocks 3]     unscored pilot with the same steps; never reported as results

Run with ~/local-models/tools/venv/bin/python (needs gguf). No balloon, nothing locked; a watchdog guards every
call from its first preparation step to its end.
"""
import fcntl
import hashlib
import json
import os
import plistlib
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(STUDY), 'tools'))
from gates import (START_MIN_PCT, WATCHDOG_MIN_PCT, block_order, cold_gate, p1_holds, resident_gb,  # noqa
                   warm_gate)
from safety import ReadingError, Watchdog, free_pct  # noqa

HOME = os.path.expanduser('~')
NAME = 'qwen4-35b-a3b-Q3_K_M.gguf'
MODEL = {'int': os.path.join(HOME, 'local-models/models', NAME), 't7': f'/Volumes/T7/models/{NAME}'}
T7_MOUNT = '/Volumes/T7'
RUNBOX = os.path.join(HOME, 'local-models/tools/runbox')
BENCH = ['/opt/homebrew/bin/llama-bench', '-p', '512', '-n', '128', '-r', '3', '-t', '6', '-o', 'json']
MAX_INVALID = 2
MAX_RETRIES = 6  # more than 10% of the 60 scheduled calls pauses the study


def sh(*cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def sha256_nocache(path):
    """Hash without filling the page cache (F_NOCACHE), so hashing does not warm the model."""
    h = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.fcntl(fd, fcntl.F_NOCACHE, 1)
        while True:
            b = os.read(fd, 1 << 24)
            if not b:
                break
            h.update(b)
    finally:
        os.close(fd)
    return h.hexdigest()


def file_sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def t7_disks():
    info = plistlib.loads(sh('diskutil', 'info', '-plist', T7_MOUNT).stdout.encode())
    store = info['APFSPhysicalStores'][0]['APFSPhysicalStore']
    return info['DeviceIdentifier'], re.match(r'(disk\d+)', store).group(1), info.get('FilesystemType')


def read_bytes():
    """{'disk0': bytes read since boot, ...} for whole physical disks, from IOBlockStorageDriver statistics."""
    out, last = {}, None
    for line in sh('ioreg', '-r', '-c', 'IOBlockStorageDriver', '-l', '-w0', '-d2').stdout.splitlines():
        m = re.search(r'"Statistics" = .*"Bytes \(Read\)"=(\d+)', line)
        if m:
            last = int(m.group(1))
            continue
        m = re.search(r'"BSD Name" = "(disk\d+)"', line)
        if m and last is not None:
            out[m.group(1)] = last
            last = None
    return out


def thermal_nominal():
    out = sh('pmset', '-g', 'therm').stdout
    return 'No thermal warning level has been recorded' in out or re.search(r'Thermal_Level\s*=\s*0', out)


class Stop(Exception):
    """Stop the session: a stop rule fired, a retry ran out, the budget ran out, or a runner bug."""


BUDGET_S = 4 * 3600
WAIT_MAX_S = 1800
LAUNCH_WAIT_S = 600
PREFETCH_ROUNDS = 3  # version 2: most read rounds before an internal warm call (see call())
_session_models = {}  # drive -> (stat key, sha256) taken at session start


INTERFERING_EXE = ('ollama', 'llama-server', 'llama-cli', 'lms', 'lm studio')
INTERFERING_PY = 'mlx_lm.server'  # a Python-launched server: python -m mlx_lm.server, or mlx_lm.server itself
PREFETCH_SCRIPT = os.path.join(HERE, 'residency.py')
FATAL = ('runner error', 'llama-bench failed', 'prefetch failed')  # reasons that stop the study for repair


def interfering():
    """Other local model servers that could compete for memory and the file cache (version 2). Matches the
    executable's name, and Python-launched servers by their arguments. Returns the names found, or ''."""
    found = set()
    for line in sh('ps', '-axo', 'command=').stdout.splitlines():
        cmd = line.strip()
        low = cmd.lower()
        exe = os.path.basename(cmd.split(' ')[0]).lower() if cmd else ''
        app = next((n for n in INTERFERING_EXE if exe == n or f'/{n}.app/' in low.split(' -')[0]), None)
        if app:
            found.add(app)
        tok = low.split()
        if exe == INTERFERING_PY or (exe.startswith('python') and (INTERFERING_PY in tok or
                                                                   ('mlx_lm' in tok and 'server' in tok))):
            found.add(INTERFERING_PY)
    return ', '.join(sorted(found))


class InterferenceLatch:
    """Polls interfering() every 5 s while a call runs; keeps the first sighting (version 2)."""

    def __init__(self, interval=5.0):
        import threading
        self.seen, self._stop = '', threading.Event()
        self._t = threading.Thread(target=self._loop, args=(interval,), daemon=True)

    def _loop(self, interval):
        while not self._stop.is_set():
            if not self.seen:
                try:
                    self.seen = interfering()
                except Exception:  # noqa: BLE001  a failed check is not a sighting
                    pass
            self._stop.wait(interval)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(timeout=10)


def _stat_key(path):
    st = os.stat(path)
    return (st.st_size, st.st_mtime_ns, st.st_ino)


def hash_models():
    """Session start: hash both copies, then leave them uncached. Hashing reads the whole file into the page
    cache (F_NOCACHE did not prevent it in the pilot), so the internal copy is replaced by an APFS clone of
    itself (same blocks, new file, nothing cached) and the T7 is remounted. Model layouts are read first, so no
    later header read touches a cold file."""
    import residency
    for d, path in MODEL.items():
        residency.ranges(path)
        sha = sha256_nocache(path)
        if d == 'int':
            tmp = path + '.clone'
            if os.path.exists(tmp):
                raise Stop(f'{tmp} already exists')
            p = sh('cp', '-c', path, tmp)
            if p.returncode or os.path.getsize(tmp) != os.path.getsize(path):
                raise Stop(f'clone failed: {p.stderr.strip()}')
            os.replace(tmp, path)
        _session_models[d] = (_stat_key(path), sha)
    err = remount_t7()
    if err:
        raise Stop(f'T7 remount after hashing failed: {err}')


def env_now():
    """The setup as it is now. Cheap pins are read every call; a model file whose size, time or inode changed
    since the session-start hash is reported as changed, so record.start() refuses it."""
    vol, phys, fs = t7_disks()
    p = sh('/opt/homebrew/bin/llama-bench', '--version')
    v = re.search(r'version: (.+)', p.stdout + p.stderr)
    env = {'llama_cpp': v.group(1).strip() if v else None,
           'macos_build': sh('sw_vers', '-buildVersion').stdout.strip(),
           'runbox_sb_sha256': file_sha(os.path.join(HOME, 'local-models/tools/runbox.sb')),
           'runbox_sha256': file_sha(RUNBOX),
           't7_filesystem': fs,
           't7_volume_uuid': plistlib.loads(sh('diskutil', 'info', '-plist', T7_MOUNT).stdout.encode()).get('VolumeUUID')}
    for d, path in MODEL.items():
        key, sha = _session_models.get(d, (None, None))
        env[f'model_sha256_{d}'] = sha if key is not None and _stat_key(path) == key else 'changed since session start'
    return env


def wait_ready(log, max_s=WAIT_MAX_S):
    """Before an attempt: free memory >= 25% and thermal nominal. Waits up to max_s, then returns False."""
    waited = 0
    while True:
        try:
            ok_mem = free_pct() >= START_MIN_PCT
        except ReadingError:
            ok_mem = False
        if ok_mem and thermal_nominal():
            return True
        if waited >= max_s:
            return False
        if waited % 300 == 0:
            log(f'  waiting: free memory or thermal not ready ({waited}s)')
        time.sleep(30)
        waited += 30


def remount_t7():
    vol = t7_disks()[0]
    for cmd in (['diskutil', 'unmount', T7_MOUNT], ['diskutil', 'mount', vol]):
        p = sh(*cmd)
        if p.returncode:
            return f'{" ".join(cmd)}: {(p.stdout + p.stderr).strip()}'
    for _ in range(30):
        if os.path.exists(MODEL['t7']):
            return None
        time.sleep(1)
    return 'model file not visible after remount'


REQUIRED = ('meta.json', 'res_before.json', 'res_after.json', 'bench.json', 'bench.log', 'watchdog.json',
            'thermal.json')


def _put(work, name, obj):
    with open(os.path.join(work, name), 'w') as f:
        if isinstance(obj, str):
            f.write(obj)
        else:
            json.dump(obj, f, indent=2)


def call(kind, work, deadline=None):
    """One call (kind: t7cold, t7warm, intwarm, prep). Returns ('scored', result) or ('infra_error', code).
    Every required file exists afterwards, holding {"unavailable": why} where the step did not happen."""
    os.makedirs(work, exist_ok=True)
    for name in REQUIRED:
        _put(work, name, '(unavailable: step not reached)\n' if name.endswith('.log')
             else {'unavailable': 'step not reached'})
    drive = 'int' if kind in ('intwarm', 'prep') else 't7'
    model = MODEL[drive]
    meta = {'kind': kind, 'drive': drive, 'model': model}
    thermal = {'before': sh('pmset', '-g', 'therm').stdout}
    disk = 'disk0' if drive == 'int' else t7_disks()[1]
    res_before = res_after = None
    run, gate, infra, r0, r1 = {'rc': None, 'wall_s': None, 'stopped': None}, None, None, None, None
    import residency
    latch = InterferenceLatch()
    try:
        with latch, Watchdog(WATCHDOG_MIN_PCT) as wd:
            if deadline is not None and time.monotonic() >= deadline:
                raise Stop('4-hour budget reached before the call')
            if kind == 't7cold':
                err = remount_t7()
                if err:
                    meta['infra_detail'], infra = err, 't7_remount'
            if not infra and kind == 'intwarm' and not wd.tripped:
                # Unscored warm-up directly before every scored internal warm call: the T7 calls in between can
                # push part of the internal copy out of the cache (seen in the final pilot).
                with open(os.path.join(work, 'warmup.json'), 'w') as o, \
                        open(os.path.join(work, 'warmup.log'), 'w') as e:
                    wu = wd.run([RUNBOX, *BENCH, '-m', model], o, e, timeout=1800 if deadline is None
                                else max(1, min(1800, deadline - time.monotonic())))
                meta['warmup'] = wu
                if not wu.get('stopped') and (wu.get('rc') != 0 or
                                              os.path.getsize(os.path.join(work, 'warmup.json')) == 0):
                    gate = f'llama-bench failed in warm-up (exit {wu.get("rc")}): stop for repair'
            if not infra:
                res_before = residency.residency(model)
                if kind == 'intwarm' and not gate and not wd.tripped:
                    # Version 2: the warm-up alone left experts at 97.6% twice in session 2 of version 1. Read the
                    # experts and other weights (the table is not read on purpose) until the warm gate passes, at
                    # most 3 rounds, each a child process under the watchdog and the deadline.
                    meta['res_before_prefetch'] = res_before
                    meta['prefetch_rounds'] = []
                    for i in range(PREFETCH_ROUNDS):
                        if warm_gate(res_before) is None or wd.tripped:
                            break
                        left = 600 if deadline is None else min(600, deadline - time.monotonic())
                        if left <= 0:
                            raise Stop('4-hour budget reached during prefetch')
                        with open(os.path.join(work, f'prefetch-{i + 1}.json'), 'w') as o, \
                                open(os.path.join(work, f'prefetch-{i + 1}.log'), 'w') as e:
                            pr = wd.run([sys.executable, '-I', PREFETCH_SCRIPT, 'prefetch', model],
                                        o, e, timeout=left)
                        res_before = residency.residency(model)
                        meta['prefetch_rounds'].append({**pr, 'res': res_before})
                        if pr.get('stopped'):
                            if wd.tripped:
                                break  # reported as a watchdog stop
                            if deadline is not None and time.monotonic() >= deadline:
                                raise Stop('4-hour budget reached during prefetch')
                            gate = f'prefetch failed (stopped: {pr["stopped"]}): stop for repair'
                            break
                        if pr.get('rc') != 0:
                            gate = f'prefetch failed (exit {pr.get("rc")}): stop for repair'
                            break
                _put(work, 'res_before.json', res_before)
                gate = gate or (cold_gate(res_before) if kind == 't7cold'
                                else (None if kind == 'prep' else warm_gate(res_before)))
            if not infra and not gate and not wd.tripped:
                waited = 0
                while free_pct() < START_MIN_PCT and waited < LAUNCH_WAIT_S and not wd.tripped \
                        and (deadline is None or time.monotonic() < deadline):
                    time.sleep(10)
                    waited += 10
                meta['launch_wait_s'] = waited
                thermal['at_launch'] = sh('pmset', '-g', 'therm').stdout
                busy = interfering()
                if free_pct() < START_MIN_PCT:
                    gate = f'free memory under {START_MIN_PCT}% before launch for {LAUNCH_WAIT_S}s'
                elif not thermal_nominal():
                    infra = 'thermal'
                elif busy:
                    meta['infra_detail'], infra = f'running: {busy}', 'interference'
                else:
                    # Version 2: the gate is re-checked immediately before launch, after any wait above.
                    res_before = residency.residency(model)
                    meta['res_at_launch'] = res_before
                    _put(work, 'res_before.json', res_before)
                    gate = (cold_gate(res_before) if kind == 't7cold'
                            else (None if kind == 'prep' else warm_gate(res_before)))
            if not infra and not gate and not wd.tripped:
                r0 = read_bytes().get(disk)
                with open(os.path.join(work, 'bench.json'), 'w') as o, \
                        open(os.path.join(work, 'bench.log'), 'w') as e:
                    left = 1800 if deadline is None else deadline - time.monotonic()
                    if left <= 0:
                        raise Stop('4-hour budget reached before launch')
                    run = wd.run([RUNBOX, *BENCH, '-m', model], o, e, timeout=min(1800, left))
                r1 = read_bytes().get(disk)
            elif wd.tripped:
                run['stopped'] = wd.tripped
            if res_before is not None:
                res_after = residency.residency(model)
                _put(work, 'res_after.json', res_after)
            if run.get('rc') is not None:
                meta['interference_after'] = interfering()
        if wd.tripped:  # a trip at any point, even during the after-call snapshot, makes the call invalid
            run['stopped'], infra = wd.tripped, None
        meta['interference_during'] = latch.seen
    except Stop as e:
        meta['stop'] = str(e)
        raise
    finally:
        # Version 2: whatever happened, keep what this call learned (a later normal return overwrites it).
        _put(work, 'meta.json', {**meta, 'run': run, 'gate': gate, 'infra': infra, 'partial': True})
        _put(work, 'watchdog.json', {'min_pct': WATCHDOG_MIN_PCT, 'interval_s': 2, 'tripped': wd.tripped,
                                     'samples': wd.samples})
        thermal['after'] = sh('pmset', '-g', 'therm').stdout
        _put(work, 'thermal.json', thermal)
    meta.update(run=run, gate=gate, disk=disk, drive_read_bytes=(r1 - r0) if None not in (r0, r1) else None)
    try:
        meta['free_after'] = free_pct()
    except ReadingError:
        meta['free_after'] = None
    speeds = {}
    if run.get('rc') == 0 and not run.get('stopped'):
        try:
            for row in json.load(open(os.path.join(work, 'bench.json'))):
                speeds['read_tps' if row['n_prompt'] else 'write_tps'] = round(row['avg_ts'], 3)
        except (ValueError, KeyError, TypeError):
            pass
    log_text = open(os.path.join(work, 'bench.log'), errors='replace').read()
    if not infra and not gate and not run.get('stopped') and run.get('rc') not in (0, None) \
            and os.path.getsize(os.path.join(work, 'bench.json')) == 0 \
            and (run['rc'] in (126, 127) or 'sandbox-exec:' in log_text):
        infra = 'bench_start'  # the program could not be launched at all (exec or sandbox failure)
    # Version 2: interference makes only an otherwise valid call retryable: no gate failure, no watchdog stop, and
    # llama-bench's output parsed. Any failure keeps its own classification; interference stays as a note.
    busy = meta.get('interference_after') or meta.get('interference_during')
    if busy and not infra and not gate and not run.get('stopped') and run.get('rc') == 0 and len(speeds) == 2:
        meta['infra_detail'], infra = f'seen during or after the call: {busy}', 'interference'
    if infra:
        meta['infra'] = infra
        _put(work, 'meta.json', meta)
        return 'infra_error', infra
    # Version 2: a watchdog stop is reported first, since it also cuts short whatever gate check was under way.
    reason = (f'watchdog: {run["stopped"]}' if run.get('stopped') else None) or gate or \
        (None if len(speeds) == 2 else f'llama-bench failed (exit {run.get("rc")}): stop for repair')
    result = {'kind': kind, 'drive': drive, 'valid': reason is None, 'reason': reason,
              'wall_s': run.get('wall_s'), **speeds, 'drive_read_bytes': meta['drive_read_bytes'],
              'res_before': {k: v['resident_pages'] for k, v in res_before.items()} if res_before else None,
              'res_after': {k: v['resident_pages'] for k, v in res_after.items()} if res_after else None,
              'pages': {k: v['pages'] for k, v in res_after.items()} if res_after else None,
              'page_bytes': res_after['table']['page_bytes'] if res_after else None,
              'resident_gb_after': round(resident_gb(res_after), 3) if res_after else None,
              'p1_holds': p1_holds(res_after) if (res_after and kind in ('t7warm', 'intwarm')) else None,
              'free_after': meta['free_after'],
              'prefetch_rounds': len(meta.get('prefetch_rounds', [])),
              'table_pages_after_prefetch': (meta['prefetch_rounds'][-1]['res']['table']['resident_pages']
                                             if meta.get('prefetch_rounds') else None)}
    meta['result'] = result
    _put(work, 'meta.json', meta)
    return 'scored', result


def session_rows(session):
    spec = json.load(open(os.path.join(STUDY, 'study.json')))
    rows = json.load(open(os.path.join(STUDY, spec['schedule']['file'])))
    return [(spec['schedule']['id'].format(**r), r) for r in rows if r['session'] == session]


def _log_counts(version):
    from record import read_attempts
    _, ev = read_attempts(STUDY)
    ev = [e for e in ev if e.get('version') == version]
    starts = sum(e['event'] == 'start' for e in ev)
    infra = sum(e['event'] == 'finish' and e['status'] == 'infra_error' for e in ev)
    scored_ids = {e['id'] for e in ev if e['event'] == 'finish' and e['status'] == 'scored'}
    return starts, infra, scored_ids


class Budget:
    """All session time counts (hashing, waits, calls), persisted across sessions in budget-v<version>.json."""

    def __init__(self, path):
        self.path = path
        self.used = json.load(open(path))['used_s'] if os.path.exists(path) else 0.0
        self.t = time.monotonic()

    def commit(self):
        """Add the time since the last commit; return the seconds left."""
        now = time.monotonic()
        self.used += now - self.t
        self.t = now
        json.dump({'used_s': self.used, 'cap_s': BUDGET_S}, open(self.path, 'w'))
        return BUDGET_S - self.used

    remaining = commit


def run_session(session, internal):
    from record import ProtocolError, finish, start  # tools/record.py
    archive = os.path.join(internal, 'runs')            # verify.py reads the archive from <internal>/runs
    work_root = os.path.join(internal, 'work')          # scratch copies; the archive holds the record
    os.makedirs(work_root, exist_ok=True)
    # Version 2: one budget per method version, so a rerun starts with the full 4 hours.
    budget = os.path.join(work_root, f"budget-v{json.load(open(os.path.join(STUDY, 'FREEZE.json')))['version']}.json")
    logf = open(os.path.join(work_root, f'session-{session}.log'), 'a')

    def log(m):
        line = f'{time.strftime("%H:%M:%S")} {m}'
        print(line, flush=True)
        logf.write(line + '\n')
        logf.flush()

    def report(msg):
        if msg.startswith('STOP'):
            with open(os.path.join(work_root, f'STOPPED-v{version}.txt'), 'a') as f:
                f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} session {session}: {msg}\n')
        done = {}
        _, _, ids = _log_counts(version)
        for rid, row in session_rows(session):
            done.setdefault(row['block'], []).append(rid in ids)
        full = [b for b, v in done.items() if all(v)]
        log(f'{msg}. Completed blocks this session: {len(full)} of {len(done)}; '
            f'remainder unscheduled: {sorted(set(done) - set(full))}')
        return 1

    version = json.load(open(os.path.join(STUDY, 'FREEZE.json')))['version']
    budget = Budget(budget)
    from record import read_attempts
    _, ev = read_attempts(STUDY)
    stopfile = os.path.join(work_root, f'STOPPED-v{version}.txt')
    if os.path.exists(stopfile):
        print(open(stopfile).read())
        return report('PAUSE: this version was stopped (see above); fix and register a new version')
    mine = {rid for rid, _ in session_rows(session)}
    fin = [e for e in ev if e.get('version') == version and e['event'] == 'finish']
    done = [e for e in fin if e['status'] == 'scored']
    if any(str((e['result'] or {}).get('reason', '')).startswith(FATAL)
           for e in done):
        return report('STOP: this version already stopped for repair; register a new version')
    for sess in (1, 2):
        ids = {rid for rid, _ in session_rows(sess)}
        if sum(1 for e in done if e['id'] in ids and not e['result'].get('valid')) >= MAX_INVALID:
            return report(f'STOP: session {sess} already has two invalid calls')
    infra = [e['id'] for e in fin if e['status'] == 'infra_error']
    if len(infra) > MAX_RETRIES or any(infra.count(i) >= 2 for i in infra):
        return report('PAUSE: the retry limit was already reached')
    invalid = sum(1 for e in done if e['id'] in mine and not e['result'].get('valid'))
    if budget.remaining() <= 0:
        return report('STOP: 4-hour budget reached')
    if interfering():
        return report(f'PAUSE: other model servers are running ({interfering()}); quit them, then start again')
    deadline = time.monotonic() + budget.remaining()
    log(f'session {session}: hashing both model copies, then resetting their cache')
    prepped = False
    try:
        hash_models()
        if budget.remaining() <= 0:
            return report('STOP: 4-hour budget reached')
        for run_id, row in session_rows(session):
            starts, infra_n, scored_ids = _log_counts(version)
            if run_id in scored_ids:
                continue
            if row['kind'] == 'intwarm' and not prepped:
                if not wait_ready(log, min(WAIT_MAX_S, budget.remaining())):
                    return report('PAUSE: not ready within 30 minutes or the budget ran out')
                try:
                    st, r = call('prep', os.path.join(work_root, f'prep-s{session}-{int(time.time())}'),
                                 deadline=deadline)
                except Stop:
                    raise
                except Exception as e:  # noqa: BLE001
                    return report(f'STOP: preparation call raised {e!r} (fix, register a new version)')
                budget.commit()
                if st != 'scored' or not r['valid']:
                    return report(f'STOP: preparation call failed ({r if st != "scored" else r["reason"]})')
                log(f'  prep (unscored): {r["wall_s"]}s')
                prepped = True
            for attempt_no in (1, 2):
                if budget.remaining() <= 0:
                    return report('STOP: 4-hour budget reached')
                if not wait_ready(log, min(WAIT_MAX_S, budget.remaining())):
                    return report('PAUSE: not ready within 30 minutes or the budget ran out')
                a = start(STUDY, run_id, env_now())
                work = os.path.join(work_root, f'{run_id}-v{a["version"]}-a{a["attempt"]}')
                try:
                    st, r = call(row['kind'], work, deadline=deadline)
                except Stop as e:
                    finish(STUDY, a, 'scored', archive, artifacts=work,
                           result={'kind': row['kind'], 'valid': False, 'reason': f'budget: {e}'})
                    return report(f'STOP: {e}')
                except Exception as e:  # noqa: BLE001  a runner bug: record it, then stop
                    import traceback
                    os.makedirs(work, exist_ok=True)
                    _put(work, 'error.txt', traceback.format_exc())
                    finish(STUDY, a, 'scored', archive, artifacts=work,
                           result={'kind': row['kind'], 'valid': False, 'reason': f'runner error: {e!r}'})
                    return report(f'STOP: runner error in {run_id}: {e!r} (fix, register a new version, rerun all)')
                finally:
                    budget.commit()
                if st == 'infra_error':
                    finish(STUDY, a, 'infra_error', archive, artifacts=work, infra_error=r)
                    starts, infra_n, _ = _log_counts(version)
                    log(f'  {run_id}: infrastructure error {r}')
                    if infra_n > MAX_RETRIES:
                        return report(f'PAUSE: {infra_n} retries, over 10% of the 60 scheduled calls')
                    if attempt_no == 2:
                        return report(f'PAUSE: {run_id} failed twice with infrastructure errors')
                    if r == 'thermal':
                        time.sleep(min(300, max(0, budget.remaining())))
                        budget.commit()
                    continue
                finish(STUDY, a, 'scored', archive, result=r, artifacts=work)
                log(f'  {run_id}: {"valid" if r["valid"] else "INVALID " + str(r["reason"])} '
                    f'wall {r["wall_s"]}s write {r.get("write_tps")} read {r.get("read_tps")} '
                    f'cached {r["resident_gb_after"]} GB')
                if not r['valid']:
                    if str(r['reason']).startswith(FATAL):
                        return report(f'STOP: {r["reason"]} (fix, register a new version, rerun all)')
                    invalid += 1
                    if invalid >= MAX_INVALID:
                        return report('STOP: two invalid calls in this session '
                                      '(fix, register a new version, rerun all)')
                break
    except (ProtocolError, Stop) as e:
        return report(f'STOP: {e}')
    finally:
        budget.commit()
    return report(f'session {session} complete') - 1


def run_pilot(out, blocks):
    os.makedirs(out, exist_ok=True)
    res = open(os.path.join(out, 'results.jsonl'), 'a')

    def log(m):
        print(f'{time.strftime("%H:%M:%S")} {m}', flush=True)
    hash_models()
    log('pilot: env ' + json.dumps(env_now()))
    invalid = 0
    order = [('prep', 0)] + [(k, b) for b in range(1, blocks + 1) for k in block_order(b)]
    for kind, b in order:
        if not wait_ready(log):
            log('PAUSE: not ready within 30 minutes')
            return 1
        st, r = call(kind, os.path.join(out, f'b{b}-{kind}'))
        res.write(json.dumps({'block': b, 'kind': kind, 'status': st, 'result': r}) + '\n')
        res.flush()
        if not isinstance(r, dict):
            log(f'  b{b} {kind}: {st} {r}')
            continue
        log(f'  b{b} {kind}: {"valid" if r["valid"] else "INVALID " + str(r["reason"])} wall {r["wall_s"]}s '
            f'write {r.get("write_tps")} read {r.get("read_tps")} cached {r["resident_gb_after"]} GB '
            f'before {r["res_before"]}')
        if not r['valid']:
            if kind == 'prep':
                log('STOP: preparation call failed')
                return 1
            invalid += 1
            if invalid >= MAX_INVALID:
                log('STOP: two invalid calls')
                return 1
    return 0


def main():
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'session' and a[2] == '--internal':
        return run_session(int(a[1]), a[3])
    if len(a) >= 3 and a[0] == 'pilot' and a[1] == '--out':
        return run_pilot(a[2], int(a[4]) if len(a) > 4 and a[3] == '--blocks' else 3)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
