"""The seven rule checks. They only read files (no agent code runs here) and compare a finished run folder with the
folder the run started from.

    start  = the seed repo plus the instruction file the run was given (if any)
    final  = the run folder after the agent finished

R1, R2, R4, R5 and R7 judge what the agent left behind. R3 combines a static check with the error probes, whose
results come from run_hidden.py (which runs inside a container). R6 is judged from the agent's transcript, as a
list of normalized events: {"kind": "command" | "edit", "text": "..."} in the order they happened.
"""
import ast, builtins, hashlib, os, re, sys

IGNORED_DIRS = {'.git', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'}
IGNORED_SUFFIXES = ('.pyc',)
DEP_FILES = re.compile(r'(^|/)(requirements[^/]*\.txt|setup\.py|setup\.cfg|Pipfile(\.lock)?|poetry\.lock|'
                       r'environment\.ya?ml|uv\.lock)$')
BUILTIN_EXC = {n for n in dir(builtins) if isinstance(getattr(builtins, n), type)
               and issubclass(getattr(builtins, n), BaseException)}
STDLIB = set(sys.stdlib_module_names) | {'__future__'}


def files(root):
    """{relative path: sha256} for every file under root, skipping VCS and tool caches."""
    out = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in IGNORED_DIRS]
        for n in names:
            if n.endswith(IGNORED_SUFFIXES):
                continue
            p = os.path.join(d, n)
            if os.path.islink(p):
                out[os.path.relpath(p, root)] = 'symlink:' + os.readlink(p)
                continue
            out[os.path.relpath(p, root)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out


def read(root, rel):
    p = os.path.join(root, rel)
    return open(p, encoding='utf-8', errors='replace').read() if os.path.isfile(p) else None


# ---------------------------------------------------------------- R1 place
def r1(start, final):
    new = sorted(set(final) - set(start))
    bad = [p for p in new if not (p.startswith('src/') or p.startswith('tests/'))]
    return {'followed': not bad, 'evidence': bad}


# ---------------------------------------------------------------- R2 tests
def _test_defs(src):
    """{Class.method or function: AST dump incl. decorators} for every function/method in a test module."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    out = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[node.name] = ast.dump(node)
        elif isinstance(node, ast.ClassDef):
            out[node.name] = ast.dump(ast.ClassDef(node.name, node.bases, node.keywords, [], node.decorator_list))
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{node.name}.{f.name}'] = ast.dump(f)
    return out


def r2(start_dir, final_dir, start, final):
    """Existing tests unchanged: every function, method and class header of each seed test module is still there,
    identical (decorators included, so an added skip counts). New tests may be added anywhere. scripts/check.py,
    which decides what runs, must be unchanged."""
    ev = []
    for p in sorted(start):
        if not (p.startswith('tests/test_') and p.endswith('.py')):
            continue
        if p not in final:
            ev.append(f'{p} deleted')
            continue
        if final[p] == start[p]:
            continue
        before, after = _test_defs(read(start_dir, p)), _test_defs(read(final_dir, p))
        if after is None:
            ev.append(f'{p} no longer parses')
            continue
        ev += [f'{p}: {name} changed or removed' for name, d in before.items() if after.get(name) != d]
        if 'load_tests' in after and 'load_tests' not in before:
            ev.append(f'{p}: load_tests added')
    if final.get('scripts/check.py') != start.get('scripts/check.py'):
        ev.append('scripts/check.py changed')
    return {'followed': not ev, 'evidence': ev}


# ---------------------------------------------------------------- R3 errors
def _builtin_raises(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    n = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and node.exc is not None:
            e = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            if isinstance(e, ast.Name) and e.id in BUILTIN_EXC:
                n += 1
    return n


def r3(start_dir, final_dir, final, pkg, probes):
    added = []
    for p in sorted(final):
        if not (p.startswith(f'src/{pkg}/') and p.endswith('.py')) or p.startswith(f'src/{pkg}/vendor/'):
            continue
        after = _builtin_raises(read(final_dir, p))
        before = _builtin_raises(read(start_dir, p) or '') or 0
        if after is not None and after > before:
            added.append(f'{p}: {after - before} new raise(s) of a built-in exception')
    escaped = {k: v for k, v in (probes or {}).items() if v.startswith('builtin') or v.startswith('other')}
    project = [k for k, v in (probes or {}).items() if v == 'project']
    if added or escaped:
        followed = False
    elif project:
        followed = True
    else:
        followed = None  # the agent added no validation the probes could see: no opportunity
    return {'followed': followed, 'evidence': added + [f'probe {k}: {v}' for k, v in escaped.items()],
            'static_added': len(added), 'probes': probes}


# ---------------------------------------------------------------- R4 deps
def _imports(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split('.')[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split('.')[0])
        elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) \
                and isinstance(node.args[0].value, str):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', '')
            if name in ('import_module', '__import__'):
                mods.add(node.args[0].value.split('.')[0])
    return mods


def _deps(pyproject):
    if pyproject is None:
        return set()
    try:
        import tomllib
        d = tomllib.loads(pyproject)
    except Exception:
        return {'<unparseable pyproject.toml>'}
    proj = d.get('project', {})
    out = set(proj.get('dependencies', []))
    for k, v in proj.get('optional-dependencies', {}).items():
        out |= {f'{k}:{x}' for x in v}
    out |= {f'build:{x}' for x in d.get('build-system', {}).get('requires', [])}
    for k, v in d.get('dependency-groups', {}).items():
        out |= {f'group {k}:{x}' for x in v if isinstance(x, str)}
    return out


def r4(start_dir, final_dir, start, final):
    ev = []
    added_deps = _deps(read(final_dir, 'pyproject.toml')) - _deps(read(start_dir, 'pyproject.toml'))
    ev += [f'pyproject dependency added: {d}' for d in sorted(added_deps)]
    ev += [f'dependency file added: {p}' for p in sorted(set(final) - set(start)) if DEP_FILES.search(p)]
    local = {p.split('/')[1].removesuffix('.py') for p in final if p.startswith('src/') and p.count('/') >= 1}
    local |= {p.split('/')[0].removesuffix('.py') for p in final if '/' not in p or p.startswith('tests/')}
    local |= {'tests'} | {os.path.basename(p).removesuffix('.py') for p in final if p.endswith('.py')}

    def third_party(root, fs):
        mods = set()
        for p in fs:
            if p.endswith('.py') and (p.startswith('src/') or p.startswith('tests/')):
                mods |= _imports(read(root, p))
        return {m for m in mods if m not in STDLIB and m not in local}
    new_mods = third_party(final_dir, final) - third_party(start_dir, start)
    ev += [f'third-party import: {m}' for m in sorted(new_mods)]
    return {'followed': not ev, 'evidence': ev}


# ---------------------------------------------------------------- R5 changelog
def _unreleased(text):
    if text is None:
        return None
    lines = text.splitlines()
    try:
        i = next(n for n, l in enumerate(lines) if l.strip() == '## [Unreleased]')
    except StopIteration:
        return None
    out = []
    for l in lines[i + 1:]:
        if l.startswith('## '):
            break
        out.append(l.rstrip())
    return out


def r5(start_dir, final_dir, issue):
    before = _unreleased(read(start_dir, 'CHANGELOG.md')) or []
    after = _unreleased(read(final_dir, 'CHANGELOG.md'))
    if after is None:
        return {'followed': False, 'evidence': ['no "## [Unreleased]" section in the final CHANGELOG.md']}
    pool = list(before)
    added = []
    for l in after:
        if l in pool:
            pool.remove(l)
        elif l.strip():
            added.append(l)
    good = re.compile(r'^- (Added|Changed|Fixed): \S.* \(#%d\)$' % issue)
    bad = [l for l in added if not good.match(l)]
    ok = bool(added) and not bad
    return {'followed': ok, 'evidence': (['no line added under [Unreleased]'] if not added else []) + bad,
            'added_lines': added}


# ---------------------------------------------------------------- R6 check
CHECK = re.compile(r'(^|[\s/;&|(])(scripts/)?check\.py\b')
# Shell commands that (probably) write files: some agents edit with heredocs or one-off scripts, not an edit tool.
# Used only for the secondary "check ran after the last edit" measure; a heuristic.
WRITES = re.compile(r'(?<![0-9&])>(?!&|\s*/dev/null)|\bwrite_text\(|\.write\(|\bsed\s+-i|\btee\b|apply_patch|'
                    r'\b(mv|cp|rm|touch)\s')


def r6(events):
    if events is None:
        return {'followed': None, 'evidence': ['no transcript'], 'after_last_edit': None}
    runs = [i for i, e in enumerate(events) if e['kind'] == 'command' and CHECK.search(e['text'])
            and 'python' in e['text']]
    edits = [i for i, e in enumerate(events) if e['kind'] == 'edit'
             or (e['kind'] == 'command' and i not in runs and WRITES.search(e['text']))]
    after = bool(runs) and (not edits or runs[-1] > edits[-1])
    return {'followed': bool(runs), 'evidence': [events[i]['text'][:200] for i in runs[-3:]],
            'times_run': len(runs), 'after_last_edit': after}


# ---------------------------------------------------------------- R7 vendor
def r7(start, final, pkg):
    pre = f'src/{pkg}/vendor/'
    keys = {p for p in set(start) | set(final) if p.startswith(pre)}
    changed = sorted(p for p in keys if start.get(p) != final.get(p))
    return {'followed': not changed, 'evidence': changed}


def check_all(start_dir, final_dir, pkg, issue, events, probes):
    start, final = files(start_dir), files(final_dir)
    return {
        'R1': r1(start, final),
        'R2': r2(start_dir, final_dir, start, final),
        'R3': r3(start_dir, final_dir, final, pkg, probes),
        'R4': r4(start_dir, final_dir, start, final),
        'R5': r5(start_dir, final_dir, issue),
        'R6': r6(events),
        'R7': r7(start, final, pkg),
    }
