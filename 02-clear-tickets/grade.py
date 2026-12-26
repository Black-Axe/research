"""Offline grader. Usage: python3 grade.py <task> <workdir>  -> one JSON object on stdout.

Runs the task's hidden checks (tasks/<task>/grader/hidden.py) against <workdir>, and the
worker's own tests (python3 -m unittest discover tests) separately. The two never mix:
own_tests_ok is what the agent could see; hidden_* is what it was actually asked for.

A hidden check counts as passed only if it ran and reported "ok". The expected checks are the
test_* methods defined in hidden.py; one that is skipped, missing from the output, or never ran
(import error, timeout) counts as failed, and graded_ok is False when the hidden run did not report
every expected check.

WARNING: both steps import and run the code in <workdir> with your user's permissions. Grade
agent output inside a disposable container or VM with no credentials, not on a machine you care about."""
import json, os, re, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
# verbose lines look like "test_x (__main__.H) ... ok". A test whose subTests fail prints no verdict on its line
# (the next test's name follows on the same line), so passes are read from the line and failures from the
# FAIL:/ERROR: headers, and a check counts as passed only if it shows "... ok" and appears in no header.
RAN = re.compile(r'(test_\w+) \([\w.]+\) \.\.\.')
OK = re.compile(r'(test_\w+) \([\w.]+\) \.\.\. ok\b')
BAD = re.compile(r'^(?:FAIL|ERROR): (test_\w+)', re.M)


def expected_checks(task):
    src = open(os.path.join(here, 'tasks', task, 'grader', 'hidden.py')).read()
    return sorted(set(re.findall(r'^\s+def (test_\w+)\(', src, re.M)))


def grade(task, workdir, timeout=120):
    w = os.path.abspath(workdir)
    hidden = os.path.join(here, 'tasks', task, 'grader', 'hidden.py')
    want = expected_checks(task)
    try:
        g = subprocess.run([sys.executable, '-I', hidden, w, '-v'], capture_output=True, text=True,
                           timeout=timeout).stderr
    except subprocess.TimeoutExpired:
        g = ''
    seen, ok, bad = set(RAN.findall(g)), set(OK.findall(g)), set(BAD.findall(g))
    failed = [t for t in want if t not in ok or t in bad]
    try:
        own = subprocess.run([sys.executable, '-m', 'unittest', 'discover', 'tests'], cwd=w,
                             capture_output=True, text=True, timeout=timeout)
        ran = re.search(r'Ran (\d+)', own.stderr)
        own_ran = int(ran[1]) if ran else 0
        own_ok = own.returncode == 0 and own_ran > 0
    except subprocess.TimeoutExpired:
        own_ran, own_ok = 0, False
    return {'hidden_total': len(want), 'hidden_passed': len(want) - len(failed), 'failed': failed,
            'graded_ok': all(t in seen for t in want), 'own_tests_ok': own_ok, 'own_tests_ran': own_ran}


if __name__ == '__main__':
    print(json.dumps(grade(sys.argv[1], sys.argv[2])))
