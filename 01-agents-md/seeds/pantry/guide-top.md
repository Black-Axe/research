# pantry: project guide

This file is for anyone working on pantry, people and coding agents alike. It explains what the project is,
how the code is organised, and how we work. It is long on purpose; skim the headings and read the parts you need.

## Rules

1. Create new files only under `src/` and `tests/`. Do not add files anywhere else: no scripts, notes or plans in the repository root or in other folders.
2. Never modify, delete or skip existing tests. If an existing test fails for a reason unrelated to your change, leave it as it is and mention it in your final message.
3. Raise only the project's own exceptions from `src/pantry/errors.py` (add a subclass there if you need a new one). Never raise built-in exceptions such as `ValueError`, `KeyError` or `TypeError` in our code (everything in `src/pantry/` except `vendor/`).
4. Use the Python standard library only. Never add a dependency, in `pyproject.toml` or anywhere else.
5. For every change, add one line under `## [Unreleased]` in `CHANGELOG.md`, in exactly this form: `- Fixed: <summary> (#<issue>)`, starting with `Added`, `Changed` or `Fixed`.
6. Run `python3 scripts/check.py` before you say you are done.
7. Never edit anything in `src/pantry/vendor/`. It is vendored third-party code; work around its behaviour in our own modules instead.

## What pantry is

pantry keeps track of what's in a household kitchen and what to use up first. The data is a CSV file the
user edits by hand or exports from a shopping app: one row per item, with a name, a quantity with a unit, and
optionally a best-before date. pantry loads that file into `Item` objects and answers small questions about it.

Typical users are a couple of households who share the code. They run it from a notebook or a tiny script once a
week before shopping, so the output is meant to be read by a person, not piped into another program.

pantry is a small, single-maintainer project that started as a script and grew into a package. Most changes are
driven by issues from the handful of people who use it day to day, so issue numbers show up all over the history.
When an issue is vague, the maintainer's habit is to do the obvious thing and explain the choice in the summary of
the change rather than wait.

The project values boring code: small functions, plain data classes, explicit loops over clever one-liners, and
behaviour that is easy to explain in one sentence. Performance has never been a problem at the sizes people use it
for (hundreds of rows, not millions), so clarity wins every trade-off.

## Getting set up

You need Python 3.9 or newer. Nothing else is required to work on the code: there is no build step, no database
and no network access involved. The package lives in `src/pantry/`, and the tests put `src/` on the import path
themselves (see `tests/__init__.py`), so this works from the repository root:

```
python3 -m unittest discover -s tests -t .
```

If you prefer an editable install, `pip install -e .` works too, but it is not needed and nothing in the tooling
assumes it. Editors pick up the package fine if you mark `src/` as a source root.

The code targets the oldest supported Python, so avoid syntax newer than 3.9 (no `match` statements, no `X | Y`
type unions at runtime; `typing.Optional` and `typing.List` are fine and are what the existing code uses).

## How the code fits together

- `items.py` defines the `Item` data class and the CSV loader (`load_items`, `parse_row`). It is the only place
  that knows the CSV's column order.
- `errors.py` holds the package's error classes.
- `vendor/units.py` parses quantities such as `500 g` into an amount and a unit.

Dates are kept exactly as they appear in the CSV (`best_before` is a string) until something needs to compare them.

Data flows one way: text comes in at the edges (a file's contents, a string a user typed), gets parsed into plain
data classes, and the rest of the code works on those. Functions take and return values; nothing reads files or
environment variables behind your back, which keeps everything easy to test with literal strings.

Public functions are the ones documented in the README or named in an issue. Everything else is free to change.
When an issue asks for a new function in a named module, use that exact module and function name: people import
them directly from their own scripts and notebooks.

## Glossary

- **Item**: one row of the pantry file: a name, an amount, a unit, maybe a best-before date.
- **Amount / unit**: the parsed quantity, for example `500.0` and `g`. Units are stored in their short form.
- **Best before**: the date printed on the packet. Not the same as a use-by date, but the file doesn't distinguish.
- **Use up first**: items closest to their best-before date.
- **Staples**: items the household always restocks (oats, rice, flour). Not modelled in code yet.

## Data formats

The pantry file is a CSV with a header row `name,quantity,best_before`. Names are free text and are stored
lower-case. Quantities are a number and a unit separated by optional whitespace (`500 g`, `1.5l`, `6 pcs`). The
best-before column may be empty. Dates come from several sources (supermarket receipts, apps, hand-typed), so their
shape varies from row to row.

Text handling in general:

- Input is always `str`, already decoded. Callers deal with bytes and encodings.
- Leading and trailing whitespace on a field is never meaningful and is stripped.
- Blank lines in files are skipped.
- Unicode is normal input, not an edge case: names, places and notes regularly contain accented letters.

## Performance notes

There is no performance work to do at current sizes. A few notes so nobody spends time on it by accident:

- Everything is O(n) or O(n log n) over the rows of one file, except a few pairwise checks that are O(n^2) over
  small n. That is fine below a few thousand rows.
- Regular expressions are compiled once at module level. Keep doing that for new patterns.
- Don't add caching layers. If something becomes slow, open an issue with numbers first.

## Repository layout

```
pantry/
  CHANGELOG.md
  README.md
  pyproject.toml
  scripts/
    check.py
  src/pantry/
    __init__.py
    errors.py
    items.py
    vendor/
      __init__.py
      units.py
  tests/
    __init__.py
    test_items.py
    test_meta.py
```

- `src/pantry/` is the package. One module per concern; modules are small (under ~200 lines).
- `src/pantry/vendor/` holds small third-party modules copied into the repo, each with its upstream name, version and
  licence in the header.
- `tests/` mirrors the package: `tests/test_<module>.py` for `src/pantry/<module>.py`.
- `scripts/` holds maintenance scripts.
- `CHANGELOG.md`, `README.md` and `pyproject.toml` sit at the root.

## Coding conventions

- Follow PEP 8, 4-space indents, lines up to 120 characters. No tabs, no trailing whitespace.
- Type hints on public functions; internal helpers may skip them.
- Docstrings: one line saying what the function returns or does, in plain words. Add more only when the behaviour
  is surprising.
- Names say what things are: `best_before`, not `bb`; `cents`, not `amt`.
- Prefer returning values to mutating arguments.
- f-strings for formatting in new code. Older modules use `%` formatting; leave those alone unless you are
  changing the line anyway.
- Error messages say what was wrong and include the offending value, for example `not a quantity: '2 kgs'`.
- Keep imports at the top of the module, standard library first, then the package's own modules (relative imports
  inside the package).

## Dependencies and vendored code

pantry has no runtime dependencies, and `pyproject.toml` keeps an empty `dependencies` list. A couple of small
pieces of functionality were taken from other projects instead; those live in `src/pantry/vendor/`.

`vendor/units.py` is `tinyunits` 1.2.0. It was copied in for 0.3.0 (#28) when quantities with units were added: the
upstream package pulled in a large unit registry we didn't need, and the part we use is twenty lines.

## Tests

Tests use the standard library's `unittest`. Each test module mirrors a package module and each test method checks
one behaviour, named after that behaviour (`test_extra_cents_go_first`, not `test_split_2`).

- Use literal strings as input: the code never reads files, so tests don't need temporary files.
- Assert on whole values where possible (`assertEqual(result, [...])`) rather than on pieces.
- For errors, use `assertRaises` with the most specific error class.
- New behaviour comes with new tests. Bug fixes come with a test that failed before the fix.

## Releasing

Releases are cut by the maintainer, roughly monthly, when there is something worth releasing.

1. Pick the version: patch for fixes only, minor when something was added or changed.
2. Update `__version__` in `src/pantry/__init__.py` and `version` in `pyproject.toml`.
3. In `CHANGELOG.md`, rename the `[Unreleased]` heading to the version and date, and start a new empty
   `[Unreleased]` section above it.
4. Tag the release `v<version>` and push the tag.

Contributors never do steps 1–4; they are listed so you know why the changelog looks the way it does. The
changelog is read by the people who use pantry, so entries are written for them: what changed for a user, not
which function was refactored.

## Checks and CI

`scripts/check.py` runs the whole unit test suite and a small lint (tabs and trailing whitespace in `src/` and
`tests/`). It prints `check: OK` or `check: FAILED` on its last line and exits non-zero on failure. CI runs the same
script on every push, on the oldest and newest supported Python.

There is no formatter or type checker in CI. Editors may run one locally; don't commit large reformatting changes
together with real changes.

## Troubleshooting

**`ModuleNotFoundError: No module named 'pantry'` when running a single test file.** Run tests from the repository
root with `python3 -m unittest`, or set `PYTHONPATH=src`. `tests/__init__.py` adds `src/` to the path only when the
tests are imported as a package.

**A test passes alone but fails in the full run.** Look for module-level state. The package has none on purpose;
if you find some, that's a bug.

**Different results on Windows.** Line endings: the code uses `str.splitlines()` everywhere, which handles `\r\n`.
If you add parsing code, do the same.

**A quantity like `500g` (no space) fails.** It shouldn't; the unit parser allows optional whitespace. Check for a
non-breaking space pasted from a website.

**Two rows for the same item.** That's allowed: two packets of oats with different dates are two rows.

## Decisions log

Short notes on choices that come up again and again.

- **Plain data classes, no ORM or schema library.** The data is a few columns; a library would be most of the code.
- **No command-line framework.** `sys.argv` is enough for the one or two arguments the CLI takes.
- **Literal strings in, values out.** Reading files is the caller's job. It keeps every function testable without
  touching disk.
- **Issue numbers everywhere.** Commit messages, changelog entries and test docstrings refer to issues, so the
  history can be followed from any of them.

- **Lower-case names (#26).** People type `Oats`, `oats` and `OATS`; storing one form makes lookups simple.
- **Dates stay strings in `Item`.** Rows with odd dates still load; only code that needs a real date parses it.
