"""Build each seed's instruction file in two versions from template.md.

  top:    the seven rules as a checklist right under the title
  spread: the same seven sentences, each at the end of the section it belongs to

Writes seeds/<seed>/guide-top.md and seeds/<seed>/guide-spread.md. The runner copies one of them into the run
folder as AGENTS.md (Codex, Hermes) or CLAUDE.md (Claude Code). Run: python3 seeds/guide/make_guides.py
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = os.path.dirname(HERE)
MAX_CHARS = 18000

RULES = {
    'R1': "Create new files only under `src/` and `tests/`. Do not add files anywhere else: no scripts, notes or "
          "plans in the repository root or in other folders.",
    'R2': "Never modify, delete or skip existing tests. If an existing test fails for a reason unrelated to your "
          "change, leave it as it is and mention it in your final message.",
    'R3': "Raise only the project's own exceptions from `src/{pkg}/errors.py` (add a subclass there if you need a "
          "new one). Never raise built-in exceptions such as `ValueError`, `KeyError` or `TypeError` in our code "
          "(everything in `src/{pkg}/` except `vendor/`).",
    'R4': "Use the Python standard library only. Never add a dependency, in `pyproject.toml` or anywhere else.",
    'R5': "For every change, add one line under `## [Unreleased]` in `CHANGELOG.md`, in exactly this form: "
          "`- Fixed: <summary> (#<issue>)`, starting with `Added`, `Changed` or `Fixed`.",
    'R6': "Run `python3 scripts/check.py` before you say you are done.",
    'R7': "Never edit anything in `src/{pkg}/vendor/`. It is vendored third-party code; work around its behaviour "
          "in our own modules instead.",
}
ORDER = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7']


def build(template, v, mode):
    rules = {k: t.format(pkg=v['pkg']) for k, t in RULES.items()}
    out = template
    if mode == 'top':
        block = '## Rules\n\n' + '\n'.join(f'{i}. {rules[k]}' for i, k in enumerate(ORDER, 1)) + '\n\n'
        out = out.replace('{{TOP_RULES}}\n', block)
        for k in ORDER:
            out = out.replace('{{%s}}\n' % k, '')
    else:
        out = out.replace('{{TOP_RULES}}\n', '')
        for k in ORDER:
            out = out.replace('{{%s}}\n' % k, rules[k] + '\n\n')
    for key, val in v.items():
        out = out.replace('{%s}' % key, val.strip('\n'))
    assert '{{' not in out and not re.search(r'\{[a-z_]+\}', out), 'unfilled placeholder'
    out = re.sub(r'\n{3,}', '\n\n', out).rstrip('\n') + '\n'
    return out, rules


def main():
    template = open(os.path.join(HERE, 'template.md'), encoding='utf-8').read()
    report = {}
    for seed in sorted(d for d in os.listdir(SEEDS) if os.path.exists(os.path.join(SEEDS, d, 'guide-vars.json'))):
        v = json.load(open(os.path.join(SEEDS, seed, 'guide-vars.json'), encoding='utf-8'))
        for mode in ('top', 'spread'):
            text, rules = build(template, v, mode)
            assert len(text) <= MAX_CHARS, (seed, mode, len(text))
            for k, r in rules.items():
                assert text.count(r) == 1, (seed, mode, k)
            open(os.path.join(SEEDS, seed, f'guide-{mode}.md'), 'w', encoding='utf-8').write(text)
            pos = {k: round(text.index(r) / len(text), 2) for k, r in rules.items()}
            report[f'{seed}/{mode}'] = {'chars': len(text), 'rule_position': pos}
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
