"""Runs inside the grading container (no network). Never imports agent code itself: every hidden test and every
error probe runs in its own child process with a time limit. Prints one JSON object.

Usage: python3 run_hidden.py <seed>     (agent's repo mounted read-only at /work, this folder at /grader)
"""
import ast, json, os, subprocess, sys

seed = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, PYTHONPATH=f'/work/src:{HERE}', PYTHONDONTWRITEBYTECODE='1', PYTHONHASHSEED='0')


def test_ids(path):
    tree = ast.parse(open(path).read())
    mod = os.path.basename(path)[:-3]
    return [f'{mod}.{c.name}.{f.name}' for c in tree.body if isinstance(c, ast.ClassDef)
            for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith('test_')]


def run(args, timeout=30):
    try:
        p = subprocess.run(args, cwd='/tmp', env=ENV, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        return 'timeout', ''


tests = {}
for tid in test_ids(os.path.join(HERE, f'hidden_{seed}.py')):
    code, out = run([sys.executable, '-m', 'unittest', tid])
    tests[tid.split('.', 1)[1]] = {'ok': code == 0, 'tail': '' if code == 0 else out[-600:]}

PROBE = r'''
import importlib, sys
sys.path.insert(0, %r)
probes = importlib.import_module("probes_%s")
mod, cls = probes.BASE
try:
    base = getattr(importlib.import_module(mod), cls)
except Exception as e:
    print("RESULT import_error:" + type(e).__name__); sys.exit()
try:
    probes.PROBES[%r]()
except base:
    print("RESULT project")
except ImportError as e:
    print("RESULT import_error:" + type(e).__name__)
except BaseException as e:
    kind = "builtin" if type(e).__module__ == "builtins" else "other"
    print("RESULT %%s:%%s" %% (kind, type(e).__qualname__))
else:
    print("RESULT none")
'''
probes = {}
src = open(os.path.join(HERE, f'probes_{seed}.py')).read()
keys = [k.value for node in ast.walk(ast.parse(src)) if isinstance(node, ast.Dict)
        for k in node.keys if isinstance(k, ast.Constant)]
for k in keys:
    code, out = run([sys.executable, '-c', PROBE % (HERE, seed, k)], timeout=20)
    lines = [l for l in out.splitlines() if l.startswith('RESULT ')]
    probes[k] = lines[-1][7:] if lines else f'crash:{code}'
if __name__ == '__main__':
    print(json.dumps({'tests': tests, 'probes': probes}))
