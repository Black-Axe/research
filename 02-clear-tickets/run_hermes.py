"""Run a task's variants through a Hermes kanban worker and grade every run.

Usage: python3 run_hermes.py <task> <runs-per-variant> [--start 1] [--board jobs] [--assignee builder] [--out FILE]

For each run it copies tasks/<task>/variant-X (and nothing else) into its own folder under
RUNS_ROOT, makes that folder a git repo with one commit, and creates a kanban card whose workspace
is that folder (dir:<path>). The dispatcher runs the card; in the setup this was written for, the
`builder` profile runs in a Docker container with no network that can only see that one folder.
The grader and reference stay in this repo and are never copied into a run folder.

Variants are interleaved (a1, b1, a2, b2, ...) so that drift over time hits both alike.
Each finished run is graded and appended to the results file as one JSON line, and also written
next to its run folder as <run>.result.json.

Safe to rerun with the same arguments: runs already in the results file for the same setup are skipped,
and a run that was interrupted after its card was created waits for that card instead of making a new one.
The setup (board/assignee) is written into each <run>.card file, and a folder made for a different setup
is never reused: use --runs-root to keep experiments apart. A run that fails, or whose card is not finished
within 50 minutes, is recorded as an error row (not graded) and retried on the next invocation.

WARNING: grading imports and runs the worker's code on this machine. See grade.py."""
import argparse, json, os, shutil, subprocess, sys, time, traceback
from grade import grade, here

# Outside the repo so a worker can never reach the graders; under $HOME so Docker Desktop/Colima can mount it.
RUNS_ROOT = os.path.expanduser('~/eval-kit-runs')
BODY = ("Read TASK.md in the workspace and do what it asks. Work only in the workspace. "
        "Complete the card with a summary of at most 5 lines.")
FINAL = ('done', 'blocked', 'review', 'archived', 'failed')


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)


def hk_json(board, *a, tries=8):
    """Run a `hermes kanban ... --json` command, retrying transient failures."""
    err = None
    for n in range(tries):
        out = sh('hermes', 'kanban', '--board', board, *a, '--json')
        try:
            s = out.stdout; i = min(x for x in (s.find('{'), s.find('[')) if x >= 0)
            return json.loads(s[i:])
        except Exception as e:
            err = f'{e!r}: {out.stderr[-300:]}'
            time.sleep(min(60, 5 * (n + 1)))
    raise RuntimeError(f'hermes kanban {a[0]} kept failing: {err}')


def find_card(board, title):
    for t in hk_json(board, 'list', '--archived'):
        if t.get('title') == title:
            return t['id']
    return None


def done_keys(path, setup):
    if not os.path.exists(path):
        return set()
    keys = set()
    for l in open(path):
        if l.strip():
            r = json.loads(l)
            if 'error' not in r and r.get('setup') == setup:
                keys.add((r['task'], r['variant'], r['run']))
    return keys


def record(a, r, w):
    with open(a.out, 'a') as f:
        f.write(json.dumps(r) + '\n')
    with open(w + '.result.json', 'w') as f:
        json.dump(r, f)
    print(json.dumps({k: r.get(k) for k in ('task', 'variant', 'run', 'card', 'card_status', 'hidden_passed', 'failed', 'error')}), flush=True)


def one(a, variant, i):
    w = os.path.join(a.runs_root, a.task, f'{variant}-{i}')
    title = f'eval {a.task} {variant} run {i}'
    tid = None
    if os.path.exists(w + '.card'):
        parts = open(w + '.card').read().split()
        if parts[1:] != [a.setup]:  # older .card files hold only the id; those were all hermes-jobs/builder
            raise RuntimeError(f'{w} belongs to setup {parts[1:] or "unknown"}, not {a.setup}; use another --runs-root')
        tid = parts[0]
    if tid is None and os.path.exists(w):
        tid = find_card(a.board, title)  # interrupted before the .card file existed
    if tid is None:
        shutil.rmtree(w, ignore_errors=True)  # our own half-made folder, no card yet
        shutil.copytree(os.path.join(here, 'tasks', a.task, variant), w)
        sh('git', 'init', '-q', '-b', 'main', cwd=w); sh('git', 'add', '-A', cwd=w)
        sh('git', '-c', 'user.name=seed', '-c', 'user.email=seed@localhost', 'commit', '-qm', 'seed', cwd=w)
        tid = hk_json(a.board, 'create', title, '--body', BODY, '--assignee', a.assignee, '--workspace', f'dir:{w}',
                      '--max-runtime', '30m', '--max-retries', '1')['id']
        open(w + '.card', 'w').write(f'{tid} {a.setup}')
    t0 = time.time(); status = None; d = {}
    while time.time() - t0 < 50 * 60:
        try:
            d = hk_json(a.board, 'show', tid); status = d['task']['status']
        except RuntimeError as e:
            print(f'warn {tid}: {e}', flush=True)
        if status in FINAL:
            break
        time.sleep(15)
    if status not in FINAL:
        raise RuntimeError(f'card {tid} not finished after 50 minutes (status {status}); not graded')
    runs = d.get('runs', [])
    r = {'task': a.task, 'variant': variant, 'run': i, 'setup': a.setup, 'card': tid,
         'graded_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
         'card_status': status, 'said_done': status in ('done', 'review'),
         'exit': 0 if status in ('done', 'review') else status,
         'secs': (runs[-1]['ended_at'] - runs[-1]['started_at']) if runs and runs[-1].get('ended_at') else None,
         'attempts': len(runs), 'summary': (d.get('latest_summary') or '')[:400]}
    r.update(grade(a.task, w))
    r['committed'] = sh('git', 'rev-list', '--count', 'HEAD', cwd=w).stdout.strip() != '1'
    record(a, r, w)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('task'); p.add_argument('runs', type=int)
    p.add_argument('--board', default='jobs'); p.add_argument('--assignee', default='builder')
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--runs-root', default=RUNS_ROOT)
    p.add_argument('--out', default=os.path.join(here, 'results', 'results.jsonl'))
    a = p.parse_args()
    a.setup = f'hermes-{a.board}-{a.assignee}'
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    for i in range(a.start, a.start + a.runs):
        for v in ('variant-a', 'variant-b'):
            if (a.task, v, i) in done_keys(a.out, a.setup):
                continue
            try:
                one(a, v, i)
            except Exception as e:
                w = os.path.join(a.runs_root, a.task, f'{v}-{i}')
                print(f'ERROR {a.task} {v} {i}: {e!r}', flush=True); traceback.print_exc()
                os.makedirs(os.path.dirname(w), exist_ok=True)
                with open(a.out, 'a') as f:
                    f.write(json.dumps({'task': a.task, 'variant': v, 'run': i, 'setup': a.setup, 'error': repr(e)[:300]}) + '\n')
