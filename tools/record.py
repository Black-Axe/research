#!/usr/bin/env python3
"""The attempt log. Every scored run goes through start() before it begins and finish() the moment it ends, so
no run, retry or interruption can go unrecorded.

In a runner:
    from record import start, finish
    a = start(study, run_id, env={'cli_version': ..., 'model': ...})   # refuses on any rule break
    ... run the agent and grade it ...
    finish(study, a, 'scored', archive, result={...}, artifacts=workdir)
    # or, for a failure listed in study.json "infra_errors":
    finish(study, a, 'infra_error', archive, infra_error='container_start', artifacts=workdir)

start() refuses unless: the method is registered and signed by Sherief, no frozen file has changed, the run is
on the schedule, the environment matches the pinned setup, and this is the first attempt or the single retry
after an infrastructure error. Each event is chained to the previous line's hash and committed at once.

finish() copies the run's files into the archive (never overwriting), writes a manifest with every file's hash
to results/manifests/, and records the outcome.

Analysis code reads scored results with scored(study).

CLI: python3 tools/record.py block <study> [--write]   print (or write into README.md) the generated study record
"""
import fnmatch
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (ATTEMPTS, CORRECTIONS, MANIFESTS, PREDICTIONS, RECORD_END, RECORD_START,  # noqa
                    ProtocolError, frozen_changes, git, line_hash, load_json, method_files, now, read_attempts,
                    registration, repo_root, safe_id, schedule, sha256_bytes, sha256_file, spec_of)


def _freeze(study):
    path = os.path.join(study, 'FREEZE.json')
    if not os.path.exists(path):
        raise ProtocolError('no FREEZE.json: the method is not registered')
    return load_json(path)


def _append(study, event, message, extra_paths=()):
    lines, _ = read_attempts(study)
    event['prev'] = line_hash(lines[-1]) if lines else ''
    path = os.path.join(study, ATTEMPTS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a') as f:
        f.write(json.dumps(event, sort_keys=True) + '\n')
        f.flush()
        os.fsync(f.fileno())
    root = repo_root(study)
    rels = [os.path.relpath(os.path.join(os.path.realpath(study), p), root) for p in (ATTEMPTS, *extra_paths)]
    git(root, 'add', '--', *rels, check=True)
    git(root, 'commit', '-q', '-m', message, '--', *rels, check=True)


def _history(events, version):
    by_id = {}
    for e in events:
        if e.get('version') == version:
            by_id.setdefault(e['id'], []).append(e)
    return by_id


def start(study, run_id, env):
    freeze = _freeze(study)
    reg = registration(study, freeze)
    changes = frozen_changes(study, freeze)
    if changes:
        raise ProtocolError('the method changed after registration; no run may start:\n  ' + '\n  '.join(changes))
    spec = spec_of(study)
    rows = dict(schedule(study, spec))
    if run_id not in rows:
        raise ProtocolError(f'{run_id} is not on the schedule')
    safe_id(run_id)
    pins = spec['setups'][rows[run_id]['setup']]
    drift = {k: (v, env.get(k)) for k, v in pins.items() if env.get(k) != v}
    if drift:
        raise ProtocolError('the environment does not match the registered setup (pause the study): ' +
                            ', '.join(f'{k}: registered {a!r}, found {b!r}' for k, (a, b) in drift.items()))
    _, events = read_attempts(study)
    mine = _history(events, freeze['version']).get(run_id, [])
    starts = [e for e in mine if e['event'] == 'start']
    finishes = [e for e in mine if e['event'] == 'finish']
    if len(starts) > len(finishes):
        raise ProtocolError(f'{run_id} has an unfinished attempt: finish it first')
    if any(e['status'] == 'scored' for e in finishes):
        raise ProtocolError(f'{run_id} already has a scored result; scored runs are never rerun')
    if len(starts) >= 2:
        raise ProtocolError(f'{run_id} already had its one retry')
    attempt = len(starts) + 1
    event = {'event': 'start', 'id': run_id, 'attempt': attempt, 'version': freeze['version'],
             'registration': reg['tag'], 'started_at': now(), 'env': env}
    _append(study, event, f'Start {run_id}, attempt {attempt}')
    return {'id': run_id, 'attempt': attempt, 'version': freeze['version']}


def manifest_path(run_id, version, attempt):
    return os.path.join(MANIFESTS, run_id, f'v{version}-attempt-{attempt}.json')


def archive_dir(archive, run_id, version, attempt):
    return os.path.join(archive, run_id, f'v{version}-attempt-{attempt}')


def finish(study, attempt, status, archive, result=None, artifacts=None, infra_error=None):
    spec = spec_of(study)
    run_id, n, version = attempt['id'], attempt['attempt'], attempt['version']
    _, events = read_attempts(study)
    mine = _history(events, version).get(run_id, [])
    if not any(e['event'] == 'start' and e['attempt'] == n for e in mine):
        raise ProtocolError(f'{run_id} attempt {n} was never started')
    if any(e['event'] == 'finish' and e['attempt'] == n for e in mine):
        raise ProtocolError(f'{run_id} attempt {n} is already finished')
    if status == 'scored':
        if not isinstance(result, dict) or not result:
            raise ProtocolError('a scored finish needs a result dict')
        if infra_error:
            raise ProtocolError('a scored finish has no infra_error')
    elif status == 'infra_error':
        if infra_error not in spec['infra_errors']:
            raise ProtocolError(f'{infra_error!r} is not an infrastructure error listed in study.json; '
                                'record the run as scored (a failure) instead')
        if result:
            raise ProtocolError('an infrastructure error has no result')
    else:
        raise ProtocolError(f'unknown status {status!r}')
    if not artifacts or not os.path.isdir(artifacts):
        raise ProtocolError('every attempt must save its files: pass artifacts=<folder>')
    files = sorted(method_files(artifacts, ['*', '**']))
    if not files:
        raise ProtocolError(f'{artifacts} is empty')
    if status == 'scored':
        missing = [p for p in spec['artifacts_required'] if not any(fnmatch.fnmatch(f, p) for f in files)]
        if missing:
            raise ProtocolError(f'the run left no {missing} (artifacts_required in study.json)')
    dest = archive_dir(archive, run_id, version, n)
    if os.path.exists(dest):
        raise ProtocolError(f'{dest} already exists; the archive is never overwritten')
    shutil.copytree(artifacts, dest, symlinks=True)
    manifest = {f: sha256_file(os.path.join(dest, f)) for f in files}
    mpath = manifest_path(run_id, version, n)
    full = os.path.join(study, mpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    body = json.dumps(manifest, indent=2, sort_keys=True) + '\n'
    with open(full, 'w') as f:
        f.write(body)
    event = {'event': 'finish', 'id': run_id, 'attempt': n, 'version': version, 'status': status,
             'result': result, 'infra_error': infra_error, 'manifest_sha256': sha256_bytes(body.encode()),
             'ended_at': now()}
    _append(study, event, f'Finish {run_id}, attempt {n}: {status}', extra_paths=(mpath,))


def scored(study):
    """Scored finish events of the current method version, in the order they ended."""
    version = _freeze(study)['version']
    _, events = read_attempts(study)
    return [e for e in events if e['event'] == 'finish' and e['status'] == 'scored' and e['version'] == version]


def block(study):
    freeze = _freeze(study)
    reg = registration(study, freeze)
    spec = spec_of(study)
    _, events = read_attempts(study)
    cur = [e for e in events if e['version'] == freeze['version']]
    old = [e for e in events if e['version'] != freeze['version'] and e['event'] == 'start']
    starts = [e for e in cur if e['event'] == 'start']
    infra = [e for e in cur if e['event'] == 'finish' and e['status'] == 'infra_error']
    n_sched = len(schedule(study, spec))
    ppath = os.path.join(study, PREDICTIONS)
    preds = load_json(ppath) if os.path.exists(ppath) else {}
    cpath = os.path.join(study, CORRECTIONS)
    corrections = load_json(cpath) if os.path.exists(cpath) else []
    lines = [RECORD_START, '',
             f'**Study record.** Method version {freeze["version"]}, registered and signed on '
             f'{reg["date"][:10]} before any scored run (`{reg["tag"]}`).']
    if freeze.get('previous'):
        lines.append(f'Earlier method versions: {", ".join("v" + str(p["version"]) for p in freeze["previous"])}; '
                     f'{len(old)} run attempt(s) under them were set aside and stay in the attempt log.')
    codes = sorted({e['infra_error'] for e in infra})
    lines.append(f'{n_sched} runs scheduled, {len(scored(study))} scored, {len(starts)} attempts in all; '
                 f'{len(infra)} infrastructure retr{"y" if len(infra) == 1 else "ies"}'
                 + (f' ({", ".join(codes)})' if codes else '') + '.')
    lines += ['', '| Prediction, fixed before the runs | Result |', '|---|---|']
    for p in spec['predictions']:
        r = preds.get(p['id'], {})
        lines.append(f'| {p["id"]}: {p["text"]} | {r.get("outcome", "missing")}'
                     + (f': {r["detail"]}' if r.get('detail') else '') + ' |')
    lines.append('')
    if corrections:
        lines.append('Corrections after registration (the original analysis is kept and still reproduces):')
        for c in corrections:
            lines.append(f'- {c["date"]}: {c["what"]}')
    else:
        lines.append('Corrections after registration: none.')
    lines += ['', RECORD_END]
    return '\n'.join(lines)


def main():
    args = sys.argv[1:]
    write = '--write' in args
    args = [a for a in args if a != '--write']
    if len(args) != 2 or args[0] != 'block':
        print(__doc__)
        return 2
    study = args[1]
    text = block(study)
    if not write:
        print(text)
        return 0
    readme = os.path.join(study, 'README.md')
    body = open(readme).read()
    if RECORD_START not in body or RECORD_END not in body:
        print(f'README.md has no record block; add these two lines where it belongs:\n{RECORD_START}\n{RECORD_END}')
        return 1
    a = body.index(RECORD_START)
    b = body.index(RECORD_END) + len(RECORD_END)
    open(readme, 'w').write(body[:a] + text + body[b:])
    print('record block written')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except ProtocolError as e:
        print(e)
        sys.exit(1)
