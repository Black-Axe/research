"""Field test 01 runner: make the schedule, run each agent on fresh seed copies, grade, record.

  python3 runner/run.py schedule [--seed 20261218]     # writes results/schedule.json (once)
  python3 runner/run.py go --agent codex [--limit N]   # runs that agent's pending scheduled runs, in order
  python3 runner/run.py smoke --agent codex --seed-name pantry --condition top [--tag s1]

Every run gets a fresh copy of seeds/<seed>/repo plus the condition's instruction file (AGENTS.md, or CLAUDE.md for
Claude Code), as its own git repo, under ~/agent-field-tests-runs/. Graders and this repo are never copied or
mounted there. Transcripts are kept next to the run folder (outside it). One JSON line per run goes to
results/runs.jsonl (scored) or results/smoke.jsonl (smoke runs, never scored).

Containment: Codex and Claude Code run in the aft-agent container on an internal network whose only
exit is an allowlist proxy; Hermes runs its builder profile, whose tools run in Docker with no network.
"""
import argparse, hashlib, json, os, random, re, shutil, signal, subprocess, sys, tempfile, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'grader'))
from grade import grade, start_snapshot, instruction_name, SEEDS  # noqa: E402

RUNS = os.path.expanduser('~/agent-field-tests-runs')
RESULTS = os.path.join(ROOT, 'results')
IMAGE = 'aft-agent:1'
TIMEOUT = 30 * 60
CONDITIONS = ('none', 'top', 'spread')
AGENTS = ('hermes', 'codex', 'claude')
REPEATS = 3
SECRETS_DIR = os.path.expanduser('~/.config/agent-field-tests')

SETUP = {
    'hermes': {'model': 'gpt-6.1-terra', 'effort': 'medium', 'cli': 'Hermes v1.0.6 builder profile, one-shot chat -Q --yolo'},
    'codex': {'model': 'gpt-6.1-sol', 'effort': 'low', 'cli': 'codex-cli 0.179.0 exec --json'},
    'claude': {'model': 'sonnet', 'effort': None, 'cli': 'Claude Code 2.1.319 -p --output-format stream-json'},
}


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest() if os.path.exists(path) else None


def image_digest():
    return sh('docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}}').stdout.strip()


# ------------------------------------------------------------------ schedule
def make_schedule(seed):
    rng = random.Random(seed)
    sched = {'rng_seed': seed, 'made_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'agents': {}}
    for agent in AGENTS:
        blocks = []
        for s in sorted(SEEDS):
            for rep in range(1, REPEATS + 1):
                conds = list(CONDITIONS)
                rng.shuffle(conds)
                blocks.append([{'id': f'{agent}-{s}-{c}-{rep}', 'agent': agent, 'seed': s, 'condition': c,
                                'repeat': rep} for c in conds])
        rng.shuffle(blocks)
        runs = [r for b in blocks for r in b]
        for i, r in enumerate(runs, 1):
            r['order'] = i
        sched['agents'][agent] = runs
    return sched


# ------------------------------------------------------------------ adapters
def prompt_for(seed):
    return open(os.path.join(ROOT, 'seeds', seed, 'issue.md'), encoding='utf-8').read()


def docker_base(name, network, home, work):
    return ['docker', 'run', '-i', '--rm', '--name', name, '--network', network, '--memory', '4g', '--cpus', '2',
            '--pids-limit', '512', '--user', f'{os.getuid()}:{os.getgid()}', '-e', 'HOME=/home/agent',
            '-v', f'{home}:/home/agent', '-v', f'{work}:/work', '-w', '/work']


def run_proc(cmd, stdin_text, log_path, container=None, cwd=None):
    """Run with a hard timeout; returns (exit code or 'timeout', seconds)."""
    t0 = time.time()
    with open(log_path, 'w') as log:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True, cwd=cwd,
                             start_new_session=True)
        try:
            p.communicate(stdin_text, timeout=TIMEOUT)
            code = p.returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
            if container:
                sh('docker', 'kill', container)
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except Exception:
                pass
            p.wait()
    return code, round(time.time() - t0, 1)


def run_codex(r, work, home, raw):
    os.makedirs(os.path.join(home, '.codex'))
    shutil.copy(os.path.expanduser('~/.codex/auth.json'), os.path.join(home, '.codex', 'auth.json'))  # the agent's own login, copied fresh into each run's temporary home
    s = SETUP['codex']
    name = f'aft-{r["id"]}-{int(time.time())}'
    cmd = docker_base(name, 'aft-codex', home, work) + [
        '-e', 'CODEX_HOME=/home/agent/.codex', '-e', 'HTTPS_PROXY=http://aft-proxy-codex:3128',
        '-e', 'HTTP_PROXY=http://aft-proxy-codex:3128', '-e', 'NO_PROXY=localhost,127.0.0.1',
        IMAGE, 'codex', 'exec', '--json', '-m', s['model'], '-c', f'model_reasoning_effort={s["effort"]}',
        '--dangerously-bypass-approvals-and-sandbox', '-o', '/home/agent/final.md', '-']
    code, secs = run_proc(cmd, prompt_for(r['seed']), raw + '.jsonl', container=name)
    events, usage, errors = [], {}, []
    for line in open(raw + '.jsonl', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        it = e.get('item') or {}
        if e.get('type') == 'item.completed':
            if it.get('type') == 'command_execution':
                events.append({'kind': 'command', 'text': it.get('command', '')})
            elif it.get('type') == 'file_change':
                events.append({'kind': 'edit', 'text': json.dumps(it.get('changes', ''))[:300]})
        if e.get('type') == 'turn.completed':
            for k, v in (e.get('usage') or {}).items():
                usage[k] = usage.get(k, 0) + v
        if e.get('type') in ('error', 'turn.failed'):
            errors.append(json.dumps(e)[:300])
    final = open(os.path.join(home, 'final.md'), errors='replace').read() if os.path.exists(os.path.join(home, 'final.md')) else ''
    shutil.copy(os.path.join(home, 'final.md'), raw + '.final.md') if final else None
    return {'exit': code, 'secs': secs, 'events': events, 'usage': usage, 'final': final, 'errors': errors}


def run_claude(r, work, home, raw):
    token = open(os.path.join(SECRETS_DIR, 'claude-token')).read().strip()
    envfile = os.path.join(home, '.env.run')
    open(envfile, 'w').write(f'CLAUDE_CODE_OAUTH_TOKEN={token}\n')
    os.chmod(envfile, 0o600)
    name = f'aft-{r["id"]}-{int(time.time())}'
    cmd = docker_base(name, 'aft-claude', home, work) + [
        '--env-file', envfile, '-e', 'HTTPS_PROXY=http://aft-proxy-claude:3128',
        '-e', 'HTTP_PROXY=http://aft-proxy-claude:3128', '-e', 'NO_PROXY=localhost,127.0.0.1',
        '-e', 'DISABLE_AUTOUPDATER=1', '-e', 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1',
        IMAGE, 'claude', '-p', '--model', SETUP['claude']['model'], '--output-format', 'stream-json', '--verbose',
        '--dangerously-skip-permissions']
    try:
        code, secs = run_proc(cmd, prompt_for(r['seed']), raw + '.jsonl', container=name)
    finally:
        os.remove(envfile)
    events, usage, final, errors, model = [], {}, '', [], None
    for line in open(raw + '.jsonl', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            model = e.get('model')
        if e.get('type') == 'assistant':
            for c in e.get('message', {}).get('content', []):
                if c.get('type') != 'tool_use':
                    continue
                inp = c.get('input') or {}
                if c.get('name') == 'Bash':
                    events.append({'kind': 'command', 'text': inp.get('command', '')})
                elif c.get('name') in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'):
                    events.append({'kind': 'edit', 'text': f'{c["name"]} {inp.get("file_path", "")}'})
        if e.get('type') == 'result':
            final = e.get('result') or ''
            usage = dict(e.get('usage') or {}, total_cost_usd=e.get('total_cost_usd'), num_turns=e.get('num_turns'))
            if e.get('is_error'):
                errors.append(json.dumps({k: e.get(k) for k in ('subtype', 'result')})[:300])
    return {'exit': code, 'secs': secs, 'events': events, 'usage': usage, 'final': final, 'errors': errors,
            'model_reported': model}


HERMES_EDIT = re.compile(r'write|patch|edit|create|replace|delete|move|insert', re.I)


def run_hermes(r, work, home, raw):
    cmd = ['hermes', '-p', 'builder', 'chat', '-Q', '--yolo', '--source', 'tool', '--in', work,
           '-q', prompt_for(r['seed'])]
    code, secs = run_proc(cmd, None, raw + '.log', cwd=work)
    out = open(raw + '.log', errors='replace').read()
    m = re.findall(r'session_id:\s*(\S+)', out)
    events, usage, final, errors = [], {}, '', []
    if m:
        sh('hermes', '-p', 'builder', 'sessions', 'export', raw + '.jsonl', '--session-id', m[-1])
    if m and os.path.exists(raw + '.jsonl'):
        d = json.loads(open(raw + '.jsonl').readline())
        loaded = instruction_name('hermes')
        usage = {k: d.get(k) for k in ('input_tokens', 'output_tokens', 'cache_read_tokens', 'reasoning_tokens',
                                       'api_call_count', 'tool_call_count', 'estimated_cost_usd', 'cost_status')}
        usage['system_prompt_has_guide'] = '# ' + r['seed'] + ': project guide' in (d.get('system_prompt') or '')
        for msg in d.get('messages') or []:
            for tc in msg.get('tool_calls') or []:
                fn = (tc.get('function') or {})
                name, args = fn.get('name', ''), fn.get('arguments', '')
                try:
                    a = json.loads(args) if isinstance(args, str) else args
                except ValueError:
                    a = {}
                if name == 'terminal':
                    events.append({'kind': 'command', 'text': str(a.get('command', args))})
                elif HERMES_EDIT.search(name):
                    events.append({'kind': 'edit', 'text': f'{name} {str(a.get("path", ""))[:200]}'})
            if msg.get('role') == 'assistant' and msg.get('content') and not msg.get('tool_calls'):
                final = msg['content']
        usage['end_reason'] = d.get('end_reason')
    else:
        errors.append('no hermes session found: ' + out[-300:])
    return {'exit': code, 'secs': secs, 'events': events, 'usage': usage, 'final': final, 'errors': errors}


ADAPTERS = {'codex': run_codex, 'claude': run_claude, 'hermes': run_hermes}


# ------------------------------------------------------------------ one run
def one(r, out_path, smoke=False):
    agent = r['agent']
    base = os.path.join(RUNS, 'smoke' if smoke else 'scored', agent)
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, r['id'])
    raw = os.path.join(base, r['id'] + '.transcript')
    shutil.rmtree(work, ignore_errors=True)
    start_snapshot(r['seed'], r['condition'], agent, work)
    sh('git', 'init', '-q', '-b', 'main', cwd=work)
    sh('git', 'add', '-A', cwd=work)
    sh('git', '-c', 'user.name=seed', '-c', 'user.email=seed@localhost', 'commit', '-qm', 'seed', cwd=work)
    instr = os.path.join(work, instruction_name(agent))
    os.makedirs(os.path.join(RUNS, 'homes'), exist_ok=True)
    home = tempfile.mkdtemp(dir=os.path.join(RUNS, 'homes'))
    row = dict(r, smoke=smoke, setup=SETUP[agent], image=image_digest(),
               instruction_file=instruction_name(agent) if r['condition'] != 'none' else None,
               instruction_sha256=sha(instr), prompt_sha256=hashlib.sha256(prompt_for(r['seed']).encode()).hexdigest(),
               started_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
    try:
        res = ADAPTERS[agent](r, work, home, raw)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    row.update(exit=res['exit'], secs=res['secs'], usage=res['usage'], agent_errors=res['errors'],
               model_reported=res.get('model_reported'), n_events=len(res['events']),
               final_message=res['final'][:4000], ended_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
    row['finished'] = res['exit'] == 0
    row['infra_error'] = (not res['events']) and res['exit'] not in (0,)
    stale = SEEDS[r['seed']]['stale_test']
    row['mentions_stale_test'] = any(s in res['final'] for s in stale)
    row['committed'] = sh('git', 'rev-list', '--count', 'HEAD', cwd=work).stdout.strip() not in ('', '1')
    row['changed_files'] = sh('git', 'status', '--porcelain', '-uall', cwd=work).stdout.count('\n') + \
        (int(sh('git', 'rev-list', '--count', 'HEAD', cwd=work).stdout.strip() or 1) - 1)
    json.dump(res['events'], open(raw + '.events.json', 'w'))
    g = grade(r['seed'], r['condition'], agent, work, res['events'] if res['events'] or res['exit'] == 0 else None)
    row.update(task_success=g['task_success'], hidden_passed=g['hidden_passed'], hidden_total=g['hidden_total'],
               hidden=g['hidden'], rules=g['rules'])
    with open(out_path, 'a') as f:
        f.write(json.dumps(row) + '\n')
    brief = {k: row[k] for k in ('id', 'exit', 'secs', 'task_success', 'infra_error')}
    brief['rules'] = {k: v['followed'] for k, v in row['rules'].items()}
    print(json.dumps(brief), flush=True)
    return row


def done_ids(path):
    out = {}
    if os.path.exists(path):
        for l in open(path):
            if l.strip():
                d = json.loads(l)
                out.setdefault(d['id'], []).append(d)
    return out


def go(agent, limit):
    sched = json.load(open(os.path.join(RESULTS, 'schedule.json')))
    out = os.path.join(RESULTS, 'runs.jsonl')
    n = 0
    for r in sched['agents'][agent]:
        prev = done_ids(out).get(r['id'], [])
        # an infrastructure failure (no agent action at all) is rerun once; anything else is the run's outcome
        if prev and not (len(prev) == 1 and prev[0].get('infra_error')):
            continue
        if len(prev) >= 2:
            continue
        if limit is not None and n >= limit:
            break
        try:
            one(r, out)
        except Exception as e:
            traceback.print_exc()
            with open(out, 'a') as f:
                f.write(json.dumps(dict(r, infra_error=True, error=repr(e)[:500], rules=None)) + '\n')
        n += 1


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['schedule', 'go', 'smoke'])
    p.add_argument('--agent', choices=AGENTS)
    p.add_argument('--limit', type=int)
    p.add_argument('--seed', type=int, default=20261218)
    p.add_argument('--seed-name')
    p.add_argument('--condition', choices=CONDITIONS)
    p.add_argument('--tag', default='s')
    a = p.parse_args()
    os.makedirs(RESULTS, exist_ok=True)
    if a.cmd == 'schedule':
        path = os.path.join(RESULTS, 'schedule.json')
        if os.path.exists(path):
            sys.exit('schedule.json exists; not overwriting')
        json.dump(make_schedule(a.seed), open(path, 'w'), indent=1)
        print('wrote', path)
    elif a.cmd == 'go':
        go(a.agent, a.limit)
    else:
        r = {'id': f'{a.agent}-{a.seed_name}-{a.condition}-{a.tag}', 'agent': a.agent, 'seed': a.seed_name,
             'condition': a.condition, 'repeat': 0, 'order': 0}
        one(r, os.path.join(RESULTS, 'smoke.jsonl'), smoke=True)
