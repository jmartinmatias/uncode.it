# uncode.it

Imagine it is three in the morning and a program you wrote is awake. It reads a request, decides
an invoice should be paid, and pays it. Then the machine restarts, the program wakes up again,
reads the same request, and pays it a second time.

In the morning you have three questions. Who said it could do that? Did it happen once or twice?
And can anyone find out without taking the program's word for it? The uncomfortable part is that
most software cannot answer any of the three. The program was tested, and it passed. The tests
never asked.

This repository is an attempt to ask first. It holds 98 small pieces of software, called bricks,
and for each one the rules were written down before the code: what must always be true, what must
never happen. The rules of 97 of them are then proved in Lean, a language in which a proof is
checked by a machine and a wrong one does not compile. The code, in five languages, is tested
against those rules. And every time the code or the rules turned out to be wrong, which was often,
the fault went on a list that anyone can read.

What follows is that story in order: the idea, what "proved" can honestly mean, what went wrong on
the way, where it leads, how to try it, and what is still not done.

## 1. The idea: the rule comes before the code

Take the smallest brick that matters to the three questions, a chain. Each record in a log carries
a stamp worked out from the record before it. Change one old record and every stamp after it is
wrong. The rule is one sentence: a chain that verifies has not been edited. That sentence is
written in the brick's specification, proved in Lean, and only then built.

Every brick is made the same way, once as a specification and then in six forms:

- TypeScript, Python and Go, which are working code;
- Rust and a small checked language called lunna, which are models of the rules: files, clocks and
  the network are handed to them as values;
- a pattern in plain language, for a person or a model to think with.

Small bricks are stacked into larger ones. That is the whole method, and the rest of this page is
about how far it holds.

## 2. What "proved" means here, exactly

It would be easy to say the software is proved correct. It is not, and the difference matters.

- **What is proved:** the rules of 97 bricks, in Lean, on small models written by hand from the specs. `proofs/lean` holds 1494 theorems. Signature is the one brick not proved; it is checked against official test vectors. The code is tested against the rules, not proved. [catalog/what-proved-means.md](catalog/what-proved-means.md) is exact about the difference.
- **What is compared:** for 85 bricks the Lean definition itself is run beside the code on random cases in five languages, and all must agree (46 scripts in the test suite; one of them, `scripts/pure_diff.py`, covers 42 plain functions of levels 0 to 2). The other 13 bricks are held by tests written by hand: five whose code takes time from a real clock (timeout, race, debounce, throttle, defer) and eight not yet reached.

One assumption sits under every sentence about a log that cannot be changed unnoticed: the proofs
assume a seal that never gives the same value twice. SHA-256 is not that; it is only believed
that nobody can find two inputs that collide. Read each such sentence as "unless a collision was
found".

So there are three strengths of claim on this page, and each sentence uses the one it has earned:
proved in Lean on a model, compared with the Lean definition on random cases, or tested by hand.

## 3. What went wrong on the way

Here is the number that makes the case for the method, and it is not a flattering one.

- **What the review found:** 693 faults listed in `BUGS.md`: 314 failed the spec as it stood, 282 were choices where the spec was silent, 39 were wrong statements in the specs, 58 were missing parts. What still waits is in `CHANGELOG.md` under "Not in this release".

About one fault in twenty was in the rules themselves, a sentence in a specification that was
simply false. Some of those came to light when a proof would not go through. Many of the rest were places where two
languages had quietly made different choices and nobody had noticed, because each passed its own
tests. Each row in `BUGS.md` says what was wrong, in which languages, what kind of fault it was and
how it was found.

## 4. Where it leads: a program that can answer the three questions

Nine of the bricks stand in one column: hash, valid-text, chain, signature, record, gate, keeper,
toolbox, kept-machine. Together they give a program that acts on its own a way to answer the
morning's questions. A tool call is allowed by a rule. Where the rule says so, a person other than
the asker approves it. The start is noted before the act, and by default a request found started
after a crash is never acted on again: a person looks at it. And it is written to
a log that anyone can check again without trusting the machine that wrote it.

**1. An agent that pays, sends or publishes.**
An agent decides at three in the morning to pay an invoice. With the toolbox, the payment tool runs
only if its rule allows it, and where the rule says so, only after a person other than the asker has
approved. The start is noted before the payment is tried. If the machine dies in between, the agent
does not pay again by itself: a person looks at it.
Start from `examples/agent-harness/`. Stops at: the log records what was asked, allowed and noted,
not what happened at the bank; a request is not signed, so the log proves who approved, not who
asked. [Use case 1](catalog/use-cases.md#1-every-tool-call-goes-through-a-gate).

**2. A job of several steps that is killed halfway.**
A release bot has built and tested a version and is killed before it publishes. With kept-machine
the only state is the log, so a new process finds the job at the step where the last one left it,
and a step that already had an effect is not repeated by itself.
Start from `examples/release-bot/`, whose test kills the bot at random moments and runs two bots on
one log. Stops at: one writer at a time, one file on one machine or a shared folder, no server.
[Use case 2](catalog/use-cases.md#2-a-workflow-that-is-where-it-was-after-a-restart).

**3. An auditor who does not trust your program.**
You hand over two files, the log and the rules, and one stamp. `verify/verify.sh` checks the log
again with three separate programs (Python, TypeScript, Go) that must agree, with no access to your
machine, your keys or your code. A changed, removed or reordered entry shows.
Stops at: it checks the records, not the outside world; it rests on nobody finding two records with
the same SHA-256 stamp; the rules file and the stamp must reach the auditor by a route you do not
control. [Use case 3](catalog/use-cases.md#3-a-log-someone-else-can-check-without-trusting-you).

**4. A call to a model or an API that times out.**
A model call fails or is rate limited. retry, timeout, fallback and circuit-breaker give stated
answers: how many attempts, which error comes out, how long is waited in total, the same in
TypeScript, Python and Go. One import, no log, no keys: the cheapest case to adopt.
Stops at: in the proofs time is a number, not a clock.
[Use case 4](catalog/use-cases.md#4-calls-to-models-and-tools-that-fail-in-known-ways).

[catalog/use-cases.md](catalog/use-cases.md) gives each case with what is proved, what is only
tested and where it stops, and the order to adopt them in.

## 5. Try it

```bash
git clone https://github.com/jmartinmatias/uncode.it.git
```

```bash
python3 -B examples/errand-runner/test_errands.py
```

That runs a small program on the keeper from the checkout, with no install: requests dropped in a
folder, an approval signed with a key, no request acted on a second time after a restart.

To build and install the Python package (levels 0 to 5):

```bash
python3 scripts/build_python_package.py --verify
```

```bash
pip install packages/python/uncode-0.1.1-py3-none-any.whl
```

```python
from uncode import keeper
from uncode.toolbox import toolbox
```

To check a log that some keeper wrote, with nothing but the log and its rules:

```bash
verify/verify.sh <log.json> <rules.json> --head <the last stamp you expect>
```

## 6. The whole shelf

The column of nine is the part with the most use. The shelf it stands on is larger.

Each level is built on the ones below it. Below level 0 there is no library code, only what the
code stands on; `specs/LEVELS.md` describes all of it.

| Level | Bricks | What is there |
|---|---|---|
| −3 to −1 | none | the maths the laws rest on, the storage rules (a save survives a crash), the contracts with the runtime (clock, hashing, signatures, effects) |
| 0 | 20 | functions and values: identity, constant, compose, curry, equals, compare, clone, hash, valid-text and others |
| 1 | 23 | control flow: pipe, guard, retry, timeout, map, filter, reduce, memo, debounce, chain, signature and others |
| 2 | 16 | patterns: result, option, stream, emitter, circuit-breaker, scheduler, pool, lens, batch, record and others |
| 3 | 11 | units: api-client, cache, middleware, monitor, pipeline, queue, router, state-machine, store, worker, gate |
| 4 | 8 | components: api-gateway, auth-system, bug-detector, data-pipeline, event-bus, notification-system, task-engine, keeper |
| 5 | 5 | programs: web-service, cli-tool, agent, toolbox, kept-machine |
| 6 | 3 | council, factory, evolver: bricks that score and build bricks |
| 7 | 3 | registry, federation, genesis: several factories together |
| 8 | 3 | observer, discoverer, governor: watching use and proposing changes |
| 9 | 3 | philosopher, synthesizer, transcender: questioning the model |
| 10 | 3 | mirror, empathy, narrative: a model of the system, its users and its story |

Levels 0 to 5 are the library. Levels 6 to 10 are a worked study of a system that describes and
changes itself: specified, built, proved on models and compared like the rest, and used by nobody
yet.

| Metric | Value |
|--------|-------|
| **Unique primitives** | 98 |
| **Total implementations** | 588 |

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | L9 | L10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **TypeScript** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Python** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Go** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Reasoning** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Rust** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **lunna** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Total** | 120 | 138 | 96 | 66 | 48 | 30 | 18 | 18 | 18 | 18 | 18 | **588** |

TypeScript, Python and Go are working code. Rust and lunna are models of the rules: handlers,
files, clocks and the network are handed to them as values, and lunna has no clock and no side
effects. Reasoning is each brick as a pattern in plain language, for a person or a model to think
with (`implementations/reasoning/`). nolo (`implementations/nolo/`) is a small agent language
whose every effect goes through the gate.

## 7. The catalog

Every brick has a numbered sheet in [`catalog/`](catalog/README.md): what it does, when it was
introduced, the rules proved about it with the theorem names, the forms it exists in, whether it is
compared with its Lean definition, what it is built from and what is built on it, and the faults
found in it. The sheets and indexes are written from the repository by
`scripts/build_catalog.py`, so they cannot drift from the code without the suite failing.

| Page | What it answers |
|---|---|
| [index.md](catalog/index.md) | every brick on one line, by number |
| [by-level.md](catalog/by-level.md), [by-family.md](catalog/by-family.md), [by-date.md](catalog/by-date.md) | the same bricks by level, by what they are for, by when they came |
| [lineage.md](catalog/lineage.md) | what each brick imports and what imports it |
| [use-cases.md](catalog/use-cases.md) | what to build with it, agentic systems first |
| [improving.md](catalog/improving.md), [gaps.md](catalog/gaps.md) | the open work, in order of worth, and the lists a program can work out |
| [cross-pollination.md](catalog/cross-pollination.md) | ideas that moved from one brick to others, and moves not yet made |
| [contributing.md](catalog/contributing.md) | how to fix a fault, add a brick or add a language |
| [using.md](catalog/using.md) | import a brick from each language |
| [what-proved-means.md](catalog/what-proved-means.md) | exactly what is and is not shown |

## 8. How it is checked, every time

A claim on this page is only worth something if it is still true next month. So the numbers above
are not typed in and hoped for: the test suite counts the files and fails when this page disagrees
with them.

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

`npm test` runs ten groups: typescript, python, go, rust, lunna, nolo, readme, package, verify,
lean. Each language runs its static check first (tsc, ruff, gofmt and go vet, clippy); Go tests run
under the race detector. A group whose tool is not installed is listed as SKIP, so read the last
lines before trusting a run: without Lean on the PATH the proofs and the 46 comparisons do not run.

The lean group fails on a skipped proof, an added axiom, a theorem that rests on anything but
Lean's three standard axioms, or a count in the documents that differs from the files. The readme
group holds the numbers on this page to the files and the catalog to the repository.

## 9. Who has used it

The gate runs in one of the author's own projects and under every tool call of a nolo agent. Three programs were written on the library by outside users, AI agents new to it: `examples/errand-runner/`, `examples/agent-harness/` and `examples/release-bot/`. Levels 6 to 10 have no user outside this repository.

As of 7 Dec 2026 you can use 98 bricks from a checkout. The TypeScript package holds levels 0 and 1, the Python package levels 0 to 5; both are built locally. Nothing is on npm, PyPI or a Go proxy. [catalog/using.md](catalog/using.md) has the steps per language.

## 10. What is not done

A page that lists only what works would be the kind of page this project exists to distrust. The
five gaps that matter most to a user, from [catalog/improving.md](catalog/improving.md):

1. It cannot be installed from a registry.
2. 13 bricks have no comparison with their Lean definition, and no proof reads the code of any.
3. A keeper log is one file that grows without end.
4. Measured on one machine (`reports/measurements/`): a keeper request takes about 0.2 to 0.4 s at 10 000 records and 2 to 5 s at 100 000, because every call loads, checks and rewrites the whole log. Nothing is measured on a second machine or beyond 100 000 records.
5. Levels 6 to 10 have no user outside this repository.

## Contributing

[catalog/contributing.md](catalog/contributing.md) has the steps. In short: a fix comes with the
test that shows the fault in every language that has it, a row in `BUGS.md` with its class and how
it was found, and a list of any existing test whose expectation changed. A new brick is added when
two bricks already do the same thing by hand and have disagreed, or when a program written on the
library had to write it twice. Merging into `main`, publishing and the licence are the owner's.

## Repository layout

```
specs/level-N/name/           SPEC.md and SCENARIOS.md per brick; level-neg1, -neg2, -neg3 below
implementations/              typescript, python, go, rust, lunna, reasoning, nolo
proofs/lean/                  the Lean library (Uncode), LIBRARY.md lists every theorem
catalog/                      one sheet per brick, indexes, use cases, open work, how to contribute
examples/                     errand-runner, agent-harness, release-bot, catalog-on-registry, from-each-language
verify/                       three separate checkers of a gate log
scripts/test_all.sh           every test, by group
scripts/*_diff.py             the comparisons of code with the Lean definitions
scripts/build_*.py            the packages, the changelog, the Lean index, the catalog
BUGS.md                       every fault found, with its class and how it was found
CHANGELOG.md                  the releases, and what waits
LEAN-FOR-AGENTS.md            where this is going: an agent proposes, a small checker decides
council/, council-scores/     the criteria and scores of an AI review panel used while building
```

## License

Apache License 2.0. The text is in [LICENSE](LICENSE). Copyright 2026 José Luis Martin Matias, stated in [NOTICE](NOTICE).
