# Contributing

So you have found something wrong, or something missing, and you would like to put it right. Good.
This page is how to change a brick, add one, or add a language, and what a change must carry to be
merged. The rules are few, and none of them is there for tidiness: each exists because its absence
caused a recorded fault.

## Set up

You need Node 22, Python 3.12 or later, Go 1.22 or later, Rust (stable) and Lean 4 (the version in
`proofs/lean/lean-toolchain`, installed with elan). A group whose tool is missing is skipped when
you run everything, and fails when you name it.

```bash
npm ci
```

```bash
pip install pytest pytest-asyncio ruff
```

```bash
npm test
```

```bash
scripts/test_all.sh python go
```

The groups are: typescript, python, go, rust, lunna, nolo, readme, package, verify, lean. One trap
is worth knowing before you start. The lean group needs `lake` on the PATH, and also `npx`, `go` and
`cargo`, since it runs the code of every language beside the Lean definitions. Without one of them
the proofs and all the comparisons are skipped, so check the output for `SKIP lean` before you trust
a green run. `python3 scripts/check_proofs.py` checks the proofs alone and needs only `lake`.

## What a brick is made of

A brick is not one file. It has the seven parts below, and a change to one of them usually owes
something to the others.

| Part | Where | Checked by |
|---|---|---|
| The spec: what it does, its rules, its edge cases | `specs/level-N/name/SPEC.md`, `SCENARIOS.md` | read by people |
| The rules as theorems on a model | a section of `proofs/lean/Uncode/LevelN.lean` | `scripts/check_proofs.py` |
| Code and tests | `implementations/{typescript,python,go}/level-N/name/` | the language's group |
| The model in Rust and lunna | `implementations/rust/level-N/src/name.rs`, `implementations/lunna/level-N/name.lunna` | rust, lunna, nolo groups |
| The reasoning pattern | `implementations/reasoning/level-N/name/pattern.md`, then `python3 scripts/build_patterns_page.py`, which puts it into `docs/index.html` | read by people |
| The comparison with Lean | `scripts/name_diff.py`, listed in `scripts/test_all.sh` | lean group |
| Its sheet | `catalog/bricks/NNN-name.md` | written by `scripts/build_catalog.py` |

## To fix a fault

1. Write the test that shows it, in every language that has the fault. See it fail.
2. Fix the code. If the spec was silent or wrong, change the spec in the same commit.
3. If a rule was missing, add the theorem. If the Lean definition disagrees with the fix, change
   the definition first: the code follows the definition, not the other way round.
4. Add a row to `BUGS.md` with its class and how it was found:
   - **A**: the code failed the spec as it stood.
   - **B**: the spec was silent and a behaviour was chosen. Say which and why.
   - **L**: the spec itself stated something wrong.
   - **C**: a part was missing.
5. Update the "Running figures" line in `BUGS.md` and the same numbers in `LIBRARY.md` and `README.md`, then run:

```bash
python3 scripts/build_changelog.py
```

```bash
python3 scripts/build_catalog.py
```

```bash
python3 scripts/build_taxonomy.py
```

6. In the pull request, list every existing test whose expectation you changed, and why. A changed
   test is a changed promise.

## To add a brick

This is the one place where the answer is usually no. Add a brick only when the need has shown
itself: two bricks already do the same thing by hand and have disagreed, or a program written on
the library had to write it twice. A brick proposed because it seems useful is declined
([cross-pollination.md](cross-pollination.md) has both kinds of case).

1. Write `SPEC.md` and `SCENARIOS.md`. State every rule so that a test can fail it.
2. Write the Lean model and one theorem per rule. No `sorry`, no new axiom.
3. Write the code and tests in TypeScript, Python and Go; the model in Rust and lunna; the pattern.
4. Write the comparison script and plant faults in the code to see that it catches them. Say in
   the pull request which faults you planted.
5. Give the brick a family in `catalog/data/families.json` and a date in
   `catalog/data/introduced.json`. The build then gives it the next catalog number
   and writes it to `catalog/data/register.json`, a chain; commit that file. The number never changes.
6. Update the counts (`LIBRARY.md`, `README.md`, `proofs/lean/README.md`), and run the builders:

```bash
python3 scripts/build_lean_index.py
```

```bash
python3 scripts/build_lean_graph.py
```

```bash
python3 scripts/build_catalog.py
```

```bash
python3 scripts/build_taxonomy.py
```

## To add a language

You might think the place to begin is level 0, with the smallest bricks. It is not. Start with the
audit trail: hash, valid-text, chain, signature, record, gate. Those six are enough to read and
check a log written by any other language, and `verify/` and `scripts/mixed_writers.py` will tell
you at once whether yours agrees with the other three. A language that only models the rules, as
Rust and lunna do, takes handlers, files and clocks as values; say which kind yours is.

## How to write

- Plain words. Say "proved in Lean on a model" for a rule and "tested against the rule" for code.
  They are different claims and the difference is the point of the project.
- No number without its source. A count is read from the files by a script, or it is not written.
- A statement about speed, safety or use by others needs a measurement, a theorem or a name.
- When something is not done, say so in the place a reader will look, not only in the changelog.

## What is decided by the owner

Merging into `main`, publishing a package, the licence, and any change to the format of a log.
Open questions that wait on the owner are listed in `CHANGELOG.md` under "Not in this release".
