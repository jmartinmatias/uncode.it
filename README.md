# uncode.it

98 small building blocks of software ("bricks"), each written once as a specification and then
built in TypeScript, Python, Go, Rust, a small checked language (lunna) and as a plain-language
pattern. The rules of 97 of them are proved in Lean on a model, and the code is tested against
those rules. Every fault found on the way is on record.

The part with the most use is a column of nine bricks for programs that act on their own: an
agent's tool call is allowed by a rule, approved by a person where the rule says so, done at most
once, and written to a log that anyone can check again without trusting the machine that wrote it.

## Where it stands (7 Dec 2026)

- **What you can use today:** 98 bricks from a checkout. The TypeScript package holds levels 0 and 1, the Python package levels 0 to 5; both are built locally. Nothing is on npm, PyPI or a Go proxy. [catalog/using.md](catalog/using.md) has the steps per language.
- **What is proved:** the rules of 97 bricks, in Lean, on small models written by hand from the specs. `proofs/lean` holds 1406 theorems. Signature is the one brick not proved; it is checked against official test vectors. The code is tested against the rules, not proved. [catalog/what-proved-means.md](catalog/what-proved-means.md) is exact about the difference.
- **What is compared:** for 43 bricks the Lean definition itself is run beside the code on random cases in five languages, and all must agree (45 scripts in the test suite). The other 55 bricks, most of them at levels 0 to 2, are held by tests written by hand.
- **What the review found:** 663 faults listed in `BUGS.md`: 307 failed the spec as it stood, 277 were choices where the spec was silent, 33 were wrong statements in the specs, 46 were missing parts. What still waits is in `CHANGELOG.md` under "Not in this release".
- **Who has used it:** the gate runs in one of the author's own projects and under every tool call of a nolo agent. Three programs were written on the library by outside users, AI agents new to it: `examples/errand-runner/`, `examples/agent-harness/` and `examples/release-bot/`. Levels 6 to 10 have no user outside this repository.

## What it is for

| If you build | Use | Read |
|---|---|---|
| an agent that calls tools | toolbox on a keeper log: every call allowed by a rule, approved where needed, done once | [use case 1](catalog/use-cases.md#1-every-tool-call-goes-through-a-gate) |
| a workflow that must survive a kill | kept-machine: the state is in the same log as the effects | [use case 2](catalog/use-cases.md#2-a-workflow-that-is-where-it-was-after-a-restart) |
| anything whose actions must be checkable later | `verify/`: three separate programs re-check a log from two files | [use case 3](catalog/use-cases.md#3-a-log-someone-else-can-check-without-trusting-you) |
| calls to models and tools that fail in known ways | retry, timeout, fallback, circuit-breaker: the decision rules proved, with time as a number | [use case 4](catalog/use-cases.md#4-calls-to-models-and-tools-that-fail-in-known-ways) |

[catalog/use-cases.md](catalog/use-cases.md) gives each case with what is proved, what is only
tested and where it stops, and the order to adopt them in.

## Try it

```bash
git clone https://github.com/jmartinmatias/uncode.it.git
```

```bash
python3 -B examples/errand-runner/test_errands.py
```

That runs a small program on the keeper from the checkout, with no install: requests dropped in a
folder, an approval signed with a key, each effect done at most once across restarts.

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

## The catalog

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

## The levels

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

## How it is checked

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
lines before trusting a run: without Lean on the PATH the proofs and the 45 comparisons do not run.

The lean group fails on a skipped proof, an added axiom, a theorem that rests on anything but
Lean's three standard axioms, or a count in the documents that differs from the files. The readme
group holds the numbers on this page to the files and the catalog to the repository.

## Open work

The five that matter most to a user, from [catalog/improving.md](catalog/improving.md):

1. It cannot be installed from a registry.
2. 55 bricks have no comparison with their Lean definition, and no proof reads the code of any.
3. A keeper log is one file that grows without end.
4. Nothing is measured: there is no benchmark and no stated speed.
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

MIT
