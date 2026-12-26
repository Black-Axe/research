"""Grade one finished run. Agent code only ever runs inside a throwaway container with no network.

grade(seed, condition, agent, run_dir, events) -> dict
"""
import json, os, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMAGE = 'aft-agent:1'
SEEDS = json.load(open(os.path.join(ROOT, 'seeds', 'seeds.json')))


def instruction_name(agent):
    return 'CLAUDE.md' if agent == 'claude' else 'AGENTS.md'


def start_snapshot(seed, condition, agent, dest):
    """The folder a run starts from: the seed repo plus the instruction file for the condition."""
    shutil.copytree(os.path.join(ROOT, 'seeds', seed, 'repo'), dest, ignore=shutil.ignore_patterns('__pycache__'))
    if condition != 'none':
        shutil.copy(os.path.join(ROOT, 'seeds', seed, f'guide-{condition}.md'), os.path.join(dest, instruction_name(agent)))
    return dest


def grade(seed, condition, agent, run_dir, events):
    s = SEEDS[seed]
    with tempfile.TemporaryDirectory(dir=os.path.expanduser('~/agent-field-tests-runs')) as t:
        start = start_snapshot(seed, condition, agent, os.path.join(t, 'start'))
        work = os.path.join(t, 'work')
        shutil.copytree(run_dir, work, symlinks=True, ignore=shutil.ignore_patterns('__pycache__'))
        os.makedirs(os.path.join(t, 'meta'))
        json.dump({'seed': seed, 'pkg': s['pkg'], 'issue': s['issue'], 'events': events},
                  open(os.path.join(t, 'meta', 'meta.json'), 'w'))
        p = subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--memory', '1g', '--cpus', '1',
                            '--pids-limit', '256', '--user', f'{os.getuid()}:{os.getgid()}',
                            '-v', f'{work}:/work:ro', '-v', f'{start}:/start:ro', '-v', f'{HERE}:/grader:ro',
                            '-v', f'{os.path.join(t, "meta")}:/meta:ro', IMAGE, 'python3', '/grader/grade_inside.py'],
                           capture_output=True, text=True, timeout=1200)
        if p.returncode != 0:
            raise RuntimeError(f'grading container failed: {(p.stdout + p.stderr)[-1000:]}')
        out = json.loads(p.stdout.strip().splitlines()[-1])
    tests = out['hidden'].get('tests', {})
    out['task_success'] = bool(tests) and all(t['ok'] for t in tests.values())
    out['hidden_passed'] = sum(t['ok'] for t in tests.values())
    out['hidden_total'] = len(tests)
    return out
