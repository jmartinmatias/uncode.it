# Where it can improve

On 7 Dec 2026 ten groups of tests ran side by side on one machine, and one test failed. It was a
timing test, the kind that reads a real clock and can fail when the machine is busy. It is a small
event, and it is on this page (item 4) because a list of open work that left out the awkward parts
would not be worth your time.

This is that list: the open work, ordered by what it would be worth to someone
using the bricks. Each item says what is wrong today, the evidence, and what "done" would look
like, so that you can tell when it stops being true. The lists a program can work out (bricks with
no comparison, bricks nothing imports, bricks with most faults) are in [gaps.md](gaps.md). What
waits on a decision of the owner is in `CHANGELOG.md` under "Not in this release". Where the audit
trail goes next is one plan of its own, [MOONSHOT.md](../MOONSHOT.md).

## 1. It cannot be installed from a registry

**Today.** Nothing is on npm, PyPI or a Go proxy. The TypeScript and Python packages are built from
a checkout (`scripts/build_packages.py`, `scripts/build_python_package.py`); Go and Rust are used by
path. [using.md](using.md) has the steps.

**Done when.** `npm install`, `pip install` and `go get` work, each release is cut from a passing
suite, and the package versions match `CHANGELOG.md`. Publishing is the owner's decision, so the
useful work before it is a release script that refuses to run on a failing suite.

## 2. The code is tested against the rules, not proved

This is the gap that matters most to the project's own claim, so it gets the most steps.

**Today.** Each proof is about a small model written by hand from the spec. No proof reads the
TypeScript, Python, Go or Rust code. For 95 bricks the Lean definition is run beside the code on
random cases; hash, record and signature are compared between the languages
([gaps.md](gaps.md)). What a model leaves out is held by tests written by hand.
[what-proved-means.md](what-proved-means.md) is exact about it.

**Done when,** in steps:
1. Every brick has a comparison with its Lean definition. One driver, `scripts/pure_diff.py`,
   closed 42 bricks of levels 0 to 2 on 7 Dec 2026, and the 13 that wait or hold state followed on
   25 Dec 2026: they run on a clock the test moves (`scripts/diff_clock.py`; Go mostly on the real
   one). Left: hash, record and signature, compared between the languages only.
2. Each comparison has its planted-fault check recorded: which faults were planted and that each
   was caught. For the last 13 a second agent planted them on 25 Dec 2026, and what got through at
   first led to stronger cases; the scripts say what they still leave out.
3. For the audit trail only, code produced from the Lean definitions. Done for checking a log on
   27 Dec 2026: `verify/lean/` is compiled from them, and says what of it is only tested. Deciding
   before a tool runs is step 3 of [MOONSHOT.md](../MOONSHOT.md).

## 3. Two things are assumed

Every proof starts somewhere. These are the two places where this one takes somebody else's word.

**Today.** The audit trail assumes a seal that never collides (SHA-256) and a signature nobody can
forge (Ed25519). Signature is checked against official test vectors, not proved. Each language uses
its own library for both.

**Done when.** The assumption is stated on every sheet that rests on it (it is, in the proofs), and
the libraries used are listed per language with their versions. A proof of either is out of reach
and is not asked for.

## 4. Time, threads and the disk are models

**Today.** For timeout, retry, race, debounce, throttle, defer and circuit-breaker the proof is
about a machine where time is a number. The storage rules (level −2) are proved on a model of a
disk; the code's use of the real one is tested on Linux only. The rule for a failed folder sync on
Windows is written and has never been run on Windows.

**Done when.** The suite runs on macOS and Windows in CI, and the timing tests that can fail on a
busy machine are listed and made independent of the clock. One such test failed during the work of
7 Dec 2026 when ten groups ran side by side.

## 5. The log grows without end

**Today.** A keeper log can be given a limit. Past it the keeper goes on in a new file, the older
files stay beside it, and the checkers in `verify/` follow the link from one file to the
next and work out every summary record again for themselves. Python, TypeScript and Go read each
other's files, and the toolbox and the kept machine read such a log. At 10 000 records with a
limit of 1 000 a request takes about 55 ms where the one-file log takes about 380 ms (Python).
The limit is not on unless someone sets it, and a log with no limit still grows without end.

Since 26 Dec 2026 the summary record names only what ended in the file before it, so it no longer
grows with every finished request.

**Done when.** The default limit is decided. TypeScript and Go are measured as Python was, and the
measurement report has rows for a log with a limit.

## 6. Measured on one machine only

Item 5 says the log gets slow. How slow? That is a question with a number for an answer, and since
7 Dec 2026 there is one, from one machine.

**Today.** `scripts/measure.py` times chain, gate, keeper, toolbox and `verify/` by log length in
Python, TypeScript and Go. `reports/measurements/2026-12-07.md` was made on a quiet machine, at lengths up to
100 000. Every keeper call loads, checks and rewrites the whole log, so a request grows in step
with the length of the log: about 0.2 to 0.4 s at 10 000 records and 1.8 s (TypeScript), 2.4 s
(Go) and 4.8 s (Python) at 100 000. A toolbox call at 100 000 records took 17 s in TypeScript and
42 s in Python. No sheet states a speed yet.

**Done when.** One script measures, per language, the cost of a gate request, a keeper save and a
toolbox call, at log lengths of 100, 10 000 and 1 000 000, on more than one machine, and the numbers are written
to the sheets with the machine and the date. The first two lengths are done; 1 000 000 is not.

## 7. The gate proves who asked only where the rules list askers

**Today.** With keys, every approval is signed by its approver. Since 13 Dec 2026 a rule may list
`askers`, and under it every request is signed by its asker for its place in the log. A rule
without the list works as before: the asker is a typed name. The start and the end of an action
are not signed, and a request handed in as a slip cannot be signed. A later passing check replaces
an earlier failed one (row 514 of `BUGS.md`).

**Done when.** A slip can be signed, and the records of start and end are signed or the spec says
why they need not be.

## 8. Levels 6 to 10 have rules and no user

**Today.** The bricks of levels 6 to 10 (council, factory, evolver, registry, federation, genesis,
observer, discoverer, governor, philosopher, synthesizer, transcender, mirror, empathy, narrative)
have specs, code in six forms, proofs and comparisons. No program outside the repository uses
them. At levels 8 to 10 the three languages had three different designs until December 2026; one
was chosen per brick and the others were ported to it. The governor still keeps a part of its own
in each language.

The first trial of that kind, a use outside a brick's own tests, was made on 7 Dec 2026: the catalog's own data was put into the registry
(`examples/catalog-on-registry/`). Its lineage answers were right for every brick it held, and it
refused the 9 bricks above level 7; that limit is lifted (row 662) and the catalog generator now
takes "Used by" from the registry. The README there lists seven points still open.

**Done when.** One program that someone needs is written on them, as the errand runner was for the
keeper, and its author's list of what was missing is turned into changes. Until then these bricks
are a worked study, and the README says so.

## 9. Bricks written from scratch that the specs call compositions

**Today.** Read from the imports, 55 bricks import no other brick and are imported by none
([lineage.md](lineage.md)). Many of their specs describe them as built from lower bricks.

**Done when.** Each of those specs says one of two things and the code agrees: "built from these
bricks", with the imports to show it, or "stands alone".

## 10. Records that have fallen behind

Small, and a good first change if you want one:

- `council-scores/scores.json` has no entry for converge, hash, valid-text, chain, signature,
  record, gate, keeper, toolbox, kept-machine, or for any Rust or lunna version.

## What is not on this list

Faults. A fault that is found is fixed or written down the same day: `BUGS.md` has every one, with
its class and how it was found, and `CHANGELOG.md` has the ones that wait. This page is for the
things that are not faults and still stand between the library and wider use.
