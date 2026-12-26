"""One definition of every outcome, shared by summarize.py and make_chart.py.

Denominators:
  attempted    cards created (runner/infra error rows are excluded and reported separately)
  said_done    worker completed the card (claimed success)                     / attempted
  own_ok       its own test suite ran at least one test and passed               / said_done
  graded       the hidden checks ran and reported every expected check           / said_done
  all_hidden   graded, and every hidden check passed                             / said_done
  core         graded, and every check except the clarified ones passed           / said_done
  clarified    graded, and every clarified check passed                          / said_done
A run that could not be graded counts as failing all_hidden, core and clarified."""
import collections, json, os

here = os.path.dirname(os.path.abspath(__file__))


def load(path):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    return [r for r in rows if 'error' not in r], [r for r in rows if 'error' in r]


def clarified_checks(task):
    return set(json.load(open(os.path.join(here, 'tasks', task, 'task.json')))['clarified_checks'])


def graded(r):
    return r.get('graded_ok', 'import_or_timeout' not in r['failed'])


def outcome(r):
    c, f = clarified_checks(r['task']), set(r['failed'])
    g = graded(r)
    return {'said_done': bool(r['said_done']), 'own_ok': bool(r['said_done'] and r['own_tests_ok']),
            'graded': g, 'all_hidden': g and not f, 'core': g and not (f - c), 'clarified': g and not (f & c)}


def groups(rows):
    """{(task, variant): {'attempted': n, 'done': [rows], <outcome>: count over done rows}}"""
    by = collections.defaultdict(list)
    for r in rows:
        by[r['task'], r['variant']].append(r)
    out = {}
    for k, rs in sorted(by.items()):
        done = [r for r in rs if r['said_done']]
        g = {'attempted': len(rs), 'done': done}
        for name in ('own_ok', 'graded', 'all_hidden', 'core', 'clarified'):
            g[name] = sum(outcome(r)[name] for r in done)
        out[k] = g
    return out
