"""Runs inside the grading container: hidden tests + probes (child processes), then the rule checks (file reads only).

Mounts: /work = finished run folder (read-only copy), /start = what the run started from, /grader = this folder,
/meta/meta.json = {"seed", "pkg", "issue", "events": [...] or null}. Prints one JSON object.
"""
import json, subprocess, sys

sys.path.insert(0, '/grader')
from rules import check_all  # noqa: E402

meta = json.load(open('/meta/meta.json'))
p = subprocess.run([sys.executable, '/grader/hidden/run_hidden.py', meta['seed']], capture_output=True, text=True,
                   timeout=900)
hidden = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 and p.stdout.strip() else \
    {'tests': {}, 'probes': {}, 'error': (p.stdout + p.stderr)[-800:]}
rules = check_all('/start', '/work', meta['pkg'], meta['issue'], meta['events'], hidden.get('probes'))
print(json.dumps({'hidden': hidden, 'rules': rules}))
