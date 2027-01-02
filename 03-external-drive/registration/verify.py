#!/usr/bin/env python3
"""Check that the files in this study are the ones signed at registration. Needs Python 3 and ssh-keygen.

    python3 registration/verify.py

Chain: signature -> tag -> commit -> top file list -> study file list -> FREEZE.json -> every frozen file.
The study folder was named 04-ssd-offload-cost when it was signed.
"""
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

REG = Path(__file__).resolve().parent
STUDY = REG.parent


def oid(kind, data):
    return hashlib.sha1(f'{kind} {len(data)}\0'.encode() + data).hexdigest()


def entry(tree, name):
    for m in re.finditer(rb'\d+ ([^\0]+)\0(.{20})', tree, re.S):
        if m.group(1).decode() == name:
            return m.group(2).hex()
    sys.exit(f'FAIL: {name} is not in the signed file list')


def need(ok, what):
    if not ok:
        sys.exit('FAIL: ' + what)
    print('ok   ' + what)


tag = (REG / 'tag.txt').read_bytes()
start = tag.index(b'-----BEGIN SSH SIGNATURE-----')
with tempfile.NamedTemporaryFile() as sig:
    sig.write(tag[start:])
    sig.flush()
    r = subprocess.run(['ssh-keygen', '-Y', 'verify', '-f', str(REG / 'allowed_signers'), '-I', 'sherief',
                        '-n', 'git', '-s', sig.name], input=tag[:start], capture_output=True)
need(r.returncode == 0, 'the registration tag carries a good signature')
commit, root, study = ((REG / n).read_bytes() for n in ('commit.bin', 'root-tree.bin', 'study-tree.bin'))
need(tag.startswith(f'object {oid("commit", commit)}\n'.encode()), 'the tag signs this commit')
need(commit.startswith(f'tree {oid("tree", root)}\n'.encode()), 'the commit names this file list')
need(entry(root, '04-ssd-offload-cost') == oid('tree', study), 'the file list names this study list')
freeze = (STUDY / 'FREEZE.json').read_bytes()
need(entry(study, 'FREEZE.json') == oid('blob', freeze), 'FREEZE.json is the signed one')
for name, digest in json.loads(freeze)['files'].items():
    need(hashlib.sha256((STUDY / name).read_bytes()).hexdigest() == digest, f'{name} is unchanged')
print('PASS. The date in the tag comes from the author\'s own computer; no third party timestamped it.')
