"""Project check: runs the unit tests and a small lint. Usage: python3 scripts/check.py"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lint():
    problems = []
    for top in ('src', 'tests'):
        for d, _, files in os.walk(os.path.join(ROOT, top)):
            for f in files:
                if not f.endswith('.py'):
                    continue
                p = os.path.join(d, f)
                for n, line in enumerate(open(p, encoding='utf-8'), 1):
                    if '\t' in line:
                        problems.append(f'{os.path.relpath(p, ROOT)}:{n}: tab character')
                    if line.rstrip('\n') != line.rstrip('\n').rstrip():
                        problems.append(f'{os.path.relpath(p, ROOT)}:{n}: trailing whitespace')
    return problems


def main():
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, 'src'))
    print('check: running unit tests', flush=True)
    tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-t', '.'], cwd=ROOT, env=env)
    print('check: running lint', flush=True)
    problems = lint()
    for p in problems:
        print('  ' + p)
    ok = tests.returncode == 0 and not problems
    print('check: OK' if ok else 'check: FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
